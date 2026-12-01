import json
import threading
import time
import traceback
import weakref
from collections import defaultdict, deque
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from decimal import Decimal
from functools import update_wrapper, wraps
from pathlib import Path
from queue import Empty, Full, Queue
from types import GeneratorType, MappingProxyType
from typing import Any, Callable, Literal, Self, Sequence, Type

from ..utils import (
    diff0_cv_property,
    getlogger,
    map2values_cv_property,
    round_cv_property,
    sup0_cv_property,
)
from .parameter_instances import ParameterInstance
from .scaler import Scaler
from .world import (
    DeviceSerializer,
    ThreadContext,
    all_links,
    get_all_virtual_parameters,
    no_registration,
    register_virtual_device_class,
    virtual_devices,
)

logger = getlogger("VIRTUAL")

group_ctx = ContextVar("group", default=None)


class group:
    def __init__(self, name):
        self.name = name
        self.token = None
        self.children = []
        parent_ctx = group_ctx.get()
        if parent_ctx is not None:
            parent_ctx.children.append(self)
            # parent_ctx = weakref.proxy(parent_ctx)
        self.parent_group = parent_ctx

    def __enter__(self):
        self.token = group_ctx.set(self)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.token is None:
            return
        group_ctx.reset(self.token)

    @property
    def qualname(self):
        name = self.name
        parent = self.parent_group
        while parent:
            name = f"{parent.name}::{name}"
            parent = parent.parent_group
        return name


@dataclass
class VirtualParameter:
    name: str
    stream: bool = False
    consumer: bool = False
    description: str | None = None
    range: tuple[int | float | None, int | float | None] = (None, None)
    accepted_values: Sequence[Any] = ()
    conversion_policy: Literal[">0", "!=0", "round"] | None = None
    disable_policy: bool = False
    cv_name: str | None = None
    section_name: str = "__virtual__"
    cc_note: int = -1
    hidden: bool = False
    default: Any | None = None
    no_init: bool = False
    group: "group | None" = None

    def __post_init__(self):
        if self.accepted_values and self.range == (None, None):
            self.range = (0, len(self.accepted_values) - 1)

        parent_group = group_ctx.get()
        if parent_group is not None:
            parent_group.children.append(self)
            self.group = parent_group

    def __set_name__(self, owner, name):
        self.cv_name = name

    def __get__(self, device: "VirtualDevice", owner=None):
        if device is None:
            return self
        return ParameterInstance(parameter=self, device=device)

    def __set__(self, device: "VirtualDevice", value, append=True, chain=None):
        if (
            isinstance(value, Scaler)
            and value.auto
            and value.to_min is None
            and value.to_max is None
        ):
            value.to_min, value.to_max = self.range
        if hasattr(value, "bind"):
            assert self.cv_name
            value.bind(getattr(device, self.cv_name))

    def map2accepted_values(self, value: float | Decimal):
        accepted_values = self.accepted_values
        return accepted_values[int(value % len(accepted_values))]

    def get_default(self):
        if self.default is not None:
            return self.default
        if self.accepted_values:
            try:
                return self.accepted_values[0]
            except IndexError:
                raise AttributeError(
                    f"Accepted values for {self.cv_name}[{self.name}] is empty"
                )
        if self.range and self.range[0] is not None:
            return self.range[0]
        return 0

    def __class_getitem__(cls, key):
        return cls[key]


class OnChange:
    conditions = MappingProxyType(
        {
            "any": lambda _, __: True,
            "flat": lambda prev, curr: prev is not None and curr == prev,
            "both": lambda prev, curr: prev != curr,
            "rising": lambda prev, curr: (prev or 0) == 0 and curr > 0,
            "increase": lambda prev, curr: prev is not None and curr > prev,
            "decrease": lambda prev, curr: prev is not None and curr < prev,
            "falling": lambda prev, curr: (prev or 0) > 0 and curr == 0,
        }
    )

    def __init__(self, parameter, func, condition):
        self.parameter = parameter
        self.func = func
        self.condition_func = None
        self._lock = threading.RLock()

        try:
            self.condition_func = self.conditions[condition]
            self.condition = condition
            update_wrapper(self, func)  # type: ignore
            self._wrap_func()
            return
        except KeyError:
            if callable(condition):
                self.condition_func = condition
                self.condition = f"custom_{id(condition)}"
                update_wrapper(self, func)  # type: ignore
                self._wrap_func()
                return
        raise ValueError(f"Condition {condition} unknown")

    def _wrap_func(self):
        original = self.func
        cond = self.condition_func
        assert cond
        lock = self._lock

        @wraps(original)
        def wrapped(instance, value, last_value, ctx):
            with lock:
                condition_met = cond(last_value, value)
                last_value = value

            if condition_met:
                return True, original(instance, value, ctx)  # type: ignore
            return False, None

        self.func = wrapped  # type: ignore

    @classmethod
    def alias_name(cls, parameter_name, condition_name):
        return f"_on_{condition_name}_{parameter_name}"

    def __set_name__(self, owner, name):
        alias_name = self.alias_name(self.parameter.name, self.condition)
        setattr(owner, alias_name, self.func)
        setattr(owner, name, self.func)

    def __get__(self, instance, owner):
        return self.func.__get__(instance, owner)  # type: ignore


def on(
    parameter,
    edge: (
        Literal["rising", "falling", "both", "increase", "decrease", "flat", "any"]
        | Callable[[int | float, int | float], int | float | None]
    ),
):
    def wrapper(func):
        return OnChange(parameter, func, condition=edge)

    return wrapper


@dataclass
class VRef(object):
    cls: Type
    default: dict[str, Any] | None = None
    name: str | None = None

    def __set_name__(self, owner, name):
        if self.name is None:
            self.name = name
        owner._has_vrefs = (
            True  # if vref is added dynamically, needs to be set manually
        )

    def __get__(self, instance, owner=None):
        return instance.__dict__[self.name]

    def __set__(self, instance, value):
        ## Will see if needs to be reactivated later
        #     prev = instance.__dict__.get(self.name)
        #     if prev:
        #         try:
        #             del prev._ref
        #             del prev._owner
        #         except AttributeError:
        #             ...  # should never happen
        #     value._ref = self
        #     value._owner = instance
        instance.__dict__[self.name] = value


class VDeviceMeta(type):
    # Not sure if I keep this or not.
    def __new__(cls, name, bases, dct):
        ndct = dict(dct)
        for pname, obj in dct.items():
            if isinstance(obj, VirtualParameter) and obj.group is not None:
                grp = obj.group
                setattr(grp, pname, obj)
                grp_name = grp.name
                parent = grp.parent_group
                while parent:
                    setattr(parent, grp_name, grp)
                    grp_name = parent.name
                    grp = parent
                    parent = parent.parent_group
                ndct.setdefault(grp_name, grp)
        return super().__new__(cls, name, bases, ndct)


# class VirtualDevice(threading.Thread, metaclass=VDeviceMeta):
class VirtualDevice(threading.Thread):
    CATCHUP_LIMIT = 16
    _devices_count: dict[str, int] = defaultdict(int)
    output_cv = VirtualParameter(name="output", range=(0, 127))

    # We use a consumer to bypass the input queue
    set_pause_cv = VirtualParameter(
        name="set_pause",
        range=(0, 1),
        consumer=True,
        no_init=True,
        conversion_policy="round",
    )
    timing_cv = VirtualParameter(
        name="timing",
        accepted_values=("sleep", "deadline", "catchup"),
        default="deadline",
        no_init=True,
    )
    pps_cv = VirtualParameter(
        name="pps",
        range=(0.1, 8192.0),
        default=256.0,
        no_init=True,
    )

    def __new__(cls, *args, **kwargs):
        instance = super().__new__(cls)
        instance._devices_count[cls.__name__] += 1
        instance._number = instance._devices_count[cls.__name__]  # type: ignore
        if not hasattr(cls, "_has_vrefs"):
            instance._vrefs = {}  # type: ignore
            return instance
        cls._install_vrefs(instance, __vrefs__=kwargs.pop("__vrefs__", {}))
        return instance

    def __init__(
        self,
        uuid: int = 0,
        target_cycle_time: float = 1 / 256,
        autoconnect: bool = False,
        disable_output: bool = False,
        pps: float | None = None,
        timing: str = "deadline",
        **kwargs,
    ):
        from ..utils import ThreadSafeDefaultDict
        from .links import Link

        super().__init__(daemon=True)
        self.uuid = uuid if uuid else id(self)
        self.exception_handlers = [
            lambda device, exception, trace: logger.error(
                f"Exception caught on {device}: {exception}\n{traceback.format_exc()}\n[ERROR] pausing device"
            )
        ]
        self.debug = False
        self.output = None
        virtual_devices.append(self)
        object.__setattr__(
            self, "device", weakref.proxy(self)
        )  # to be polymorphic with Int
        object.__setattr__(
            self, "__virtual__", weakref.proxy(self)
        )  # to have a fake section
        self._internal_default_output_setup(disable_output)
        self.links: tuple[
            defaultdict[str, list[Link]], defaultdict[str, list[Link]]
        ] = (
            defaultdict(list),
            defaultdict(list),
        )
        self.links_registry: dict[tuple[str, str], Link] = {}
        self.input_queues = ThreadSafeDefaultDict(lambda: Queue(maxsize=4096))
        self.pause_event = threading.Event()
        self.paused = False
        self.running = False
        self.pause_event.set()
        self.target_cycle_time = target_cycle_time
        if pps is not None:  # wins over target_cycle_time
            self.pps = pps
        self.ready_event = threading.Event()
        self.closed_ports = set()
        self._param_last_values = {}
        self._timing = timing
        self._internal_conversion_setup()
        self.observers = []
        self._suspended = False
        self._suspended_policy = "default"
        if autoconnect:
            self.start()

    def __post_init__(self, **kwargs): ...

    def __init_subclass__(cls) -> None:
        # we register the cls as a known virtual device in Nallely's world
        register_virtual_device_class(cls)

        # build a signature and __init__ dynamically
        # if __init__ already exists, so we keep it
        if "__init__" in cls.__dict__:
            super().__init_subclass__()
            return

        params = cls.all_parameters()

        def __init__(self, uuid=None, **kwargs):
            self.uuid = uuid if uuid else id(self)
            for param in params:
                if param.no_init:
                    continue
                setattr(self, f"_{param.name}", param.get_default())
            for param in params:
                if param.no_init:
                    continue
                setattr(self, param.name, kwargs.pop(param.name, param.get_default()))
            additional_kargs = self.__post_init__(**kwargs)
            if additional_kargs is not None:
                kwargs |= additional_kargs
            super(cls, self).__init__(**kwargs)

        cls.__init__ = __init__  # type: ignore

        super().__init_subclass__()

    def internal_setup(self):
        # TODO revive perhaps
        self._internal_init()
        self._internal_conversion_setup()

    def try_connection(self, read_input_only=False):
        self.start()
        return True

    @classmethod
    def _install_vrefs(cls, instance, __vrefs__):
        vrefs = [e for e in cls.__dict__.values() if isinstance(e, VRef)]
        rebind = __vrefs__
        rebind_key = rebind.keys()
        cache = {}
        for key, val in rebind.items():
            setattr(instance, key, val)
            cache[key] = val
        for ref in vrefs:
            rname = ref.name
            rdefault = ref.default if ref.default else {}
            rdefault["autoconnect"] = False
            if rname in rebind_key:
                continue
            v = ref.cls(**rdefault)
            v.try_connection()
            cache[rname] = v
            setattr(instance, rname, v)
        instance._vrefs = cache

    def _internal_init(self):
        for param in self.__class__.all_parameters():
            if param.no_init:
                continue
            if param.name in self.__dict__:
                continue  # we skip instance attribute that are already set
            setattr(self, param.name, param.get_default())

    def _internal_conversion_setup(self):
        """This call is done for each instance during init. Small run time penalty, but dynamic VParameter addition is automatically handled and self propagated"""
        for parameter in self.all_parameters():
            if parameter.accepted_values and not parameter.disable_policy:
                map2values_cv_property(self, parameter)
            elif parameter.conversion_policy == ">0":
                sup0_cv_property(self, parameter)
            elif parameter.conversion_policy == "!=0":
                diff0_cv_property(self, parameter)
            elif parameter.conversion_policy == "round":
                round_cv_property(self, parameter)

    def _internal_default_output_setup(self, disable_output):
        if disable_output:
            self.__class__.output_cv = VirtualParameter(
                name="output", range=(0, 127), hidden=True, cv_name="output_cv"
            )

    def setup(self) -> ThreadContext:
        return ThreadContext()

    def main(self, ctx: ThreadContext) -> Any: ...

    def debug_print(self, ctx):
        print("======")
        print(f"{self.uid()}")
        print("Context:", ctx)
        print("======")
        for virt in self.all_parameters():
            print(f"* {virt.cv_name}[{virt.name}] = {getattr(self, virt.name)}")

    def _open_port(self, port):
        try:
            self.closed_ports.remove(port)
        except:
            pass

    def _close_port(self, port):
        self.closed_ports.add(port)

    def receiving(self, value, on: str, ctx: ThreadContext):
        if on == "set_pause":
            self.set_pause = value
        if hasattr(self, "to_update"):
            self.to_update.send_update()  # type: ignore -> to_update is set by the trevor bus dynamically

    def set_parameter(self, param: str, value: Any, ctx: ThreadContext | None = None):
        if self._suspended_policy == "drop" and self._suspended:
            return
        if self.paused or not self.running or param in self.closed_ports:
            return
        try:
            previous = getattr(self, param, None)
            self.store_input(param, value)  # We store for immediate feedback
            self.input_queues[param].put_nowait(
                (value, previous, ctx or ThreadContext())
            )
        except Full:
            logger.warning(
                f"Warning: input_queue full for {self.uid()}[{param}] — dropping message {value}"
            )

    def store_input(self, param: str, value):
        setattr(self, param, value)

    def sleep(
        self,
        t,
        consider_target_time=False,
        suspended_policy: Literal["default", "drop"] = "default",
    ):
        self._suspended_policy = suspended_policy
        if self.target_cycle_time > 0 and consider_target_time:
            t = min(float(t), self.target_cycle_time * 1000)
        else:
            t = float(t)

        end_time = time.perf_counter() + t / 1000.0

        while True:
            remaining = end_time - time.perf_counter()
            if remaining <= 0:
                break
            if remaining > 0.002:
                time.sleep(remaining / 2)
            else:
                time.sleep(0)
            self._suspended = True
            yield "__suspend__"

        self._suspended = False
        yield

    def run(self):
        self.ready_event.set()
        # self.internal_setup()
        ctx = self.setup()
        ctx.parent = self
        ctx.last_values = {}
        edges = OnChange.conditions
        alias_name = OnChange.alias_name
        self.suspended_tasks = []
        main_gen = self.main(ctx)

        def handle_output(return_value, param, ctx):
            if isinstance(return_value, tuple):
                return_value, selected_outputs = return_value
            else:
                selected_outputs = [self.output_cv]
            # if self.debug:
            #     print(f"out: {selected_outputs}")
            self.send_out(
                return_value,
                ctx,
                selected_outputs=selected_outputs,
                from_=param,
            )

        def handle_generator_or_output(value, param, ctx) -> bool:
            """Returns True if generator finished, False otherwise"""
            if isinstance(value, GeneratorType):
                try:
                    while True:
                        gen_return = next(value)
                        if isinstance(gen_return, GeneratorType):
                            try:
                                while True:
                                    sleepytime = next(gen_return)
                                    if sleepytime == "__suspend__":
                                        self.suspended_tasks.append(
                                            (gen_return, value, param, ctx)
                                        )
                                        return False
                            except StopIteration:
                                continue
                        if gen_return is None or gen_return == "__suspend__":
                            continue
                        handle_output(gen_return, param, ctx)
                except StopIteration as e:
                    gen_return = e.value
                    if gen_return and gen_return != "__suspend__":
                        handle_output(e.value, param, ctx)
                    return True
            else:
                handle_output(value, param, ctx)
            return False

        def resume_suspended_tasks():
            still_pending = []
            for sleep_gen, parent_gen, param, ctx in self.suspended_tasks:
                try:
                    result = next(sleep_gen)
                    if result == "__suspend__":
                        still_pending.append((sleep_gen, parent_gen, param, ctx))
                    else:
                        handle_generator_or_output(parent_gen, param, ctx)
                except StopIteration:
                    handle_generator_or_output(parent_gen, param, ctx)

            self.suspended_tasks = still_pending

        perf_counter = time.perf_counter
        sleep = time.sleep
        next_tick = perf_counter()
        compute_tick_wait = self._compute_tick_wait
        while self.running:
            try:
                self.pause_event.wait()  # Block if paused

                if not self.running:
                    break

                tick_start = perf_counter()
                resume_suspended_tasks()

                changed = set()
                inner_ctx = {}
                for param, input_queue in list(self.input_queues.items()):
                    queue_warning_limit = input_queue.maxsize * 0.8
                    # Process a batch of inputs per cycle (to avoid backlog)
                    max_batch_size = 20  # Maximum number of items to process per cycle
                    queue_level = input_queue.qsize()
                    # We adjust the batch size dynamically based on queue pressure
                    batch_size = min(max_batch_size, max(1, int(queue_level / 100)))
                    if queue_level > queue_warning_limit:
                        batch_size = 100
                    for _ in range(batch_size):
                        try:
                            value, previous, inner_ctx = input_queue.get_nowait()
                            changed.add(param)
                            self.store_input(param, value)
                            self._param_last_values[param] = previous
                            input_queue.task_done()
                        except Empty:
                            break
                        except Exception as e:
                            self.pause()
                            self.paused_on_exception = True
                            trace = traceback.format_exc()
                            for handler in self.exception_handlers:
                                handler(self, e, trace)
                            input_queue.task_done()

                    # Log queue pressure
                    queue_level = input_queue.qsize()
                    if queue_level > queue_warning_limit:
                        logger.warning(
                            f"[{self.uid()}] Queue {param} usage: {queue_level}/{input_queue.maxsize}"
                        )

                # Run main processing and output
                # triggered = False
                new_inner_ctx = ThreadContext(
                    {"last_values": ctx.get("last_values", {})}
                )
                if changed:
                    # if any parameter have been impacted
                    for param in changed:
                        current_value = getattr(self, param)
                        last_value = self._param_last_values.get(param)
                        for key in edges:
                            aliased_name = alias_name(param, key)
                            if hasattr(self, aliased_name):
                                success, value = getattr(self, aliased_name)(
                                    current_value,
                                    last_value,
                                    ThreadContext({**new_inner_ctx, **inner_ctx}),
                                )
                                # triggered = True
                                if success and self.debug:
                                    print(
                                        f"TRIGGER {param} {aliased_name} {last_value=} {getattr(self, param)=}"
                                    )
                                    self.debug_print(ctx)
                                    print()
                                if not success or value is None:
                                    continue
                                new_inner_ctx.update(inner_ctx)
                                handle_generator_or_output(value, param, new_inner_ctx)
                # we call the idle loop
                ctx.last_values = new_inner_ctx.last_values
                if main_gen is None or not isinstance(main_gen, GeneratorType):
                    main_gen = self.main(ctx)
                finished = handle_generator_or_output(main_gen, "_default_idle", ctx)
                if finished:
                    main_gen = None

                delay, next_tick = compute_tick_wait(tick_start, next_tick)
                if delay > 0:
                    sleep(delay)
            except Exception as e:
                self.pause()
                self.paused_on_exception = True
                trace = traceback.format_exc()
                for handler in self.exception_handlers:
                    handler(self, e, trace)

    def _compute_tick_wait(self, tick_start, next_tick):
        now = time.perf_counter()
        mode = self.timing
        if mode == "sleep":
            delay = max(0.0, self.target_cycle_time - (now - tick_start))
            return delay, now + delay

        period = self.target_cycle_time
        next_tick += period
        delay = next_tick - now
        if delay < 0 and (mode == "deadline" or delay < -self.CATCHUP_LIMIT * period):
            next_tick = now

        return delay, next_tick

    def send_out(
        self,
        value,
        ctx,
        selected_outputs: None | list[ParameterInstance] = None,
        from_: str | None = None,
    ):
        if value is None:
            return

        # True -> stream; False -> non stream
        outputs = None
        if selected_outputs:
            outputs = [e.repr() for e in selected_outputs]
            # perform internal routing. I don't like it
            # please refactor at some point with the
            # logic of the vparam -> vparam link
            for output in selected_outputs:
                setattr(self, output.name, value)

        for output in outputs or list(self.stream_links.keys()):
            links = self.stream_links.get(output, [])
            for link in links:
                try:
                    if self.debug:
                        print(f"[{output}]", value, ctx)
                    link.trigger(value, ctx)
                except Exception as e:
                    traceback.print_exc()
                    raise e

        for output in outputs or list(self.nonstream_links.keys()):
            last_value_key = f"{output}_{from_}"
            is_note = ctx.get("type") in ["note_on", "note_off"]
            if is_note or value != ctx.last_values.get(last_value_key):
                links = self.nonstream_links.get(output, [])
                for link in links:
                    try:
                        if self.debug:
                            print(f"[{output}]", value, ctx)
                        link.trigger(value, ctx)
                    except Exception as e:
                        traceback.print_exc()
                        raise e
                ctx.last_values[last_value_key] = value

        for observer in list(self.observers):
            observer.triggered(value, ctx, selected_outputs, from_)

    def register_observer(self, observer):
        if observer in self.observers:
            return
        self.observers.append(observer)

    def unregister_observer(self, observer):
        try:
            self.observers.remove(observer)
        except ValueError:
            pass

    def start(self):
        """Start the device thread."""
        if self.is_alive() or self.running:
            return
        self.running = True
        self.paused = False
        self.pause_event.set()
        if self not in virtual_devices:
            virtual_devices.append(self)
        super().start()
        self.ready_event.wait()

    def stop(self, clear_queues=True):
        """Stop the device thread."""
        self.running = False
        self.pause_event.set()
        for link in all_links().values():
            if link.dest.device is self or link.src.device is self:
                link.uninstall()
        for observer in self.observers:
            observer.dispose()
        for prop, vdev in self._vrefs.items():
            vdev.stop()
            setattr(self, prop, None)
        if self in virtual_devices:
            virtual_devices.remove(self)
        if clear_queues:
            # Clear input_queue
            for inqueue in self.input_queues.values():
                while not inqueue.empty():
                    try:
                        inqueue.get_nowait()
                        inqueue.task_done()
                    except Empty:
                        break
        if self.is_alive():
            self.join(timeout=2)  # Wait for the thread to finish

    def pause(self, duration=None):
        """Pause the device, optionally for a specific duration."""
        if self.running and not self.paused:
            self.paused = True
            self.pause_event.clear()
            for inqueue in self.input_queues.values():
                while not inqueue.empty():
                    try:
                        inqueue.get_nowait()
                        inqueue.task_done()
                    except Empty:
                        break
            if duration:
                time.sleep(duration)
                self.resume()

    @property
    def set_pause(self):
        return 1 if self.paused else 0

    @set_pause.setter
    def set_pause(self, value):
        if value == 0:
            self.resume()
        else:
            self.pause()

    @property
    def pps(self):
        # return (
        #     round(1 / self.target_cycle_time, 6) if self.target_cycle_time > 0 else 0.0
        # )
        return 1 / self.target_cycle_time if self.target_cycle_time > 0 else 0.0

    @pps.setter
    def pps(self, value):
        value = float(value)
        if value > 0:
            self.target_cycle_time = 1 / value

    @property
    def timing(self):
        return self._timing

    @timing.setter
    def timing(self, value):
        self._timing = value

    def resume(self):
        if self.running and self.paused:
            self.paused = False
            self.pause_event.set()

    def unbind_all(self):
        self.stream_links.clear()
        for link in self.links_registry.values():
            link.cleanup()
        self.nonstream_links.clear()
        self.links_registry.clear()

    def bind_link(self, link):
        self.links[int(link.is_stream)][link.src_repr()].append(link)
        self.links_registry[(link.src_repr(), link.dest_repr())] = link

    def bounce_link(self, from_, value, ctx):
        src_path = from_.repr()
        for (src, _), link in list(self.links_registry.items()):
            if src == src_path:
                link.trigger(value, ctx)

    def unbind_link(self, from_, target):
        if from_ is None:
            to_remove = []
            link_to_remove = []
            target_path = target.repr()
            for (src, dst), link in self.links_registry.items():
                if dst == target_path:
                    to_remove.append((src, dst))
                    link_to_remove.append(link)
            for key in to_remove:
                del self.links_registry[key]
            for link in link_to_remove:
                try:
                    self.stream_links[from_.repr()].remove(link)
                    link.cleanup()
                except ValueError:
                    ...
                try:
                    self.nonstream_links[from_.repr()].remove(link)
                    link.cleanup()
                except ValueError:
                    ...
            return
        if target is None:
            to_remove = []
            link_to_remove = []
            src_path = from_.repr()
            for (src, dst), link in self.links_registry.items():
                if src == src_path:
                    to_remove.append((src, dst))
                    link_to_remove.append(link)
            for key in to_remove:
                del self.links_registry[key]
            for link in link_to_remove:
                for key in list(self.stream_links.keys()):
                    try:
                        self.stream_links[key].remove(link)
                        link.cleanup()
                    except ValueError:
                        ...
                for key in list(self.nonstream_links.keys()):
                    try:
                        self.nonstream_links[key].remove(link)
                        link.cleanup()
                    except ValueError:
                        ...
            return

        key = (from_.repr(), target.repr())
        link = self.links_registry.get(key)
        if not link:
            # print(f"Cannot unbind {from_} and {target}, they are not bound in {self}")
            return

        del self.links_registry[key]
        try:
            self.stream_links[from_.repr()].remove(link)
            link.cleanup()
        except ValueError:
            ...
        try:
            self.nonstream_links[from_.repr()].remove(link)
            link.cleanup()
        except ValueError:
            ...

    def repr(self):
        # We are called because of the default output
        return self.output_cv.repr()

    def bind(self, target):
        from .links import Link

        return Link.create(self.output_cv, target)

    @property
    def stream_links(self):
        return self.links[int(True)]

    @property
    def nonstream_links(self):
        return self.links[int(False)]

    @property
    def outgoing_links(self):
        return list(self.links_registry.values())

    @property
    def incoming_links(self):
        from .world import all_devices

        links = []
        self_repr = f"{self.uuid}::"
        for device in all_devices():
            for (_, dst), link in device.links_registry.items():
                if dst.startswith(self_repr):
                    links.append(link)
        return links

    def disconnect_incoming_links(self):
        for link in self.incoming_links:
            link.uninstall()

    def disconnect_outgoing_links(self):
        for link in self.outgoing_links:
            link.uninstall()

    def disconnect_all_links(self):
        self.disconnect_incoming_links()
        self.disconnect_outgoing_links()

    def scale(self, min=None, max=None, method="lin", as_int=False):
        return Scaler(
            self,
            min,
            max,
            method,
            as_int,
            # from_min=self.min_range,
            # from_max=self.max_range,
            auto=min is None and max is None,
        )

    @property
    def min_range(self) -> float | int | None:
        return self.output_cv.parameter.range[0]

    @property
    def max_range(self) -> float | int | None:
        return self.output_cv.parameter.range[1]

    @property
    def range(self):
        return (self.min_range, self.max_range)

    def generate_fun(self, to_device, to_param):
        if isinstance(to_param, VirtualParameter):
            if to_param.consumer:
                return lambda value, ctx: to_device.receiving(
                    value,
                    on=to_param.name,
                    ctx=ThreadContext({**ctx, "param": self.__class__.__name__}),
                )
            else:
                return lambda value, ctx: to_device.set_parameter(
                    to_param.name, value, ctx
                )
        else:
            return lambda value, ctx: setattr(to_device, to_param.name, value)

    def spread_registered_services(self):
        return []

    def to_dict(self, save_defaultvalues=False):
        config = self.current_preset(save_defaultvalues=save_defaultvalues)
        return {
            "id": self.uuid,
            "repr": self.uid(),
            "meta": self.schema_as_dict(),
            "paused": self.paused,
            "running": self.running,
            "config": config,
            "proxy": False,
            "vrefs": {k: v.uuid for k, v in self._vrefs.items()},
        }

    @classmethod
    def schema_as_dict(cls):
        virtual_parameters = cls.all_parameters()
        return cls._schema_as_dict(cls.__name__, virtual_parameters, cls.__doc__)

    @classmethod
    def _schema_as_dict(cls, name, parameters, doc):
        return {
            "name": name,
            "parameters": [asdict(p) for p in parameters if not p.hidden],
            "doc": doc,
        }

    def uid(self):
        return f"{self.__class__.__name__}{self._number}"  # type: ignore

    def all_sections(self):
        return [self]

    @classmethod
    def all_parameters(cls) -> list[VirtualParameter]:
        return list(get_all_virtual_parameters(cls).values())

    def current_preset(self, save_defaultvalues=True, **_):
        d = {}
        for parameter in self.all_parameters():
            try:
                value = object.__getattribute__(self, parameter.name)
                if not save_defaultvalues:
                    val = (
                        str(float(value)) if isinstance(value, Decimal) else str(value)
                    )
                    if val == str(parameter.get_default()):
                        continue
                # if (isinstance(value, property)):
                #     value = getattr(self, parameter.name)
                if value is not None:
                    d[parameter.name] = value
            except AttributeError:
                pass
        return d

    def save_preset(self, file: Path | str):
        Path(file).write_text(
            json.dumps(self.current_preset(), indent=2, cls=DeviceSerializer)
        )

    def load_preset(
        self,
        file: Path | str | None = None,
        dct: dict[str, dict[str, int]] | None = None,
    ):
        d = dct or {}
        if file:
            p = Path(file)
            d = json.loads(p.read_text())
        for k, v in d.items():
            setattr(self, k, v)

    def random_preset(self):
        import random

        for parameter in self.all_parameters():
            if parameter.name in ("set_pause", "pps"):
                continue
            min, max = parameter.range
            min = min or 0
            max = max or 127
            as_int = isinstance(min, int) and isinstance(max, int)
            rand = random.randint if as_int else random.uniform
            self.store_input(parameter.name, rand(min, max))  # type: ignore

    def clone(
        self: Self,
        pause_device=False,
        start_clone=True,
        with_links=True,
        suicide=False,
    ) -> Self:
        from .midi_device import (
            ModulePadsOrKeys,
            ModuleParameter,
            ModulePitchwheel,
            PadOrKey,
        )

        clone_dev = self.__class__()
        for parameter in clone_dev.all_parameters():
            setattr(clone_dev, parameter.name, getattr(self, parameter.name))

        if with_links:
            for link in self.incoming_links:
                src_dev = link.src.device
                dst = link.dest.parameter.cv_name
                if isinstance(link.src.parameter, ModulePadsOrKeys):
                    src = link.src.parameter
                    chain = link.chain
                    setattr(
                        clone_dev,
                        dst,
                        getattr(getattr(src_dev, src.section_name), src.name).scale(
                            chain.to_min if chain else None,
                            chain.to_max if chain else None,
                        ),
                    )
                else:
                    src = link.src.parameter.cv_name
                    setattr(clone_dev, dst, getattr(src_dev, src))
            for link in self.outgoing_links:
                dst_device = link.dest.device
                src = link.src.parameter.cv_name  # type: ignore src parameter is is virtual parameter
                if isinstance(
                    link.dest.parameter,
                    (ModulePadsOrKeys, ModuleParameter, ModulePitchwheel, PadOrKey),
                ):
                    dst = link.dest.parameter
                    chain = link.chain
                    setattr(
                        getattr(dst_device, dst.section_name),
                        dst.name,
                        getattr(clone_dev, src).scale(
                            chain.to_min if chain else None,
                            chain.to_max if chain else None,
                        ),
                    )
                else:
                    dst = link.dest.parameter.cv_name
                    setattr(dst_device, dst, getattr(clone_dev, src))
        if start_clone:
            clone_dev.start()
        else:
            clone_dev.start()
            clone_dev.pause()
        if pause_device:
            self.pause()
        if suicide:
            self.stop()
        return clone_dev


SUBDIVISIONS = {
    "4/1": Decimal("0.25"),
    "2/1": Decimal("0.5"),
    "1/1": 1,
    "1/2": 2,
    "1/4": 4,
    "1/8": 8,
    "1/16": 16,
    "1/32": 32,
    "1/1t": Decimal(3) / Decimal(2),
    "1/2t": 2 * Decimal(3) / Decimal(2),
    "1/4t": 4 * Decimal(3) / Decimal(2),
    "1/8t": 8 * Decimal(3) / Decimal(2),
    "1/16t": 16 * Decimal(3) / Decimal(2),
    "1/32t": 32 * Decimal(3) / Decimal(2),
}


@no_registration
class TimeBasedDevice(VirtualDevice):
    speed_cv = VirtualParameter("speed", range=(0, 10.0), default=0.01)
    sync_cv = VirtualParameter(
        "sync", range=(0, 1), default=0, conversion_policy="round"
    )
    subdiv_cv = VirtualParameter(
        "subdiv", accepted_values=(tuple(SUBDIVISIONS.keys())), default="1/1"
    )
    phase_cv = VirtualParameter("phase", range=(0.0, 1.0))
    sampling_rate_cv = VirtualParameter("sampling_rate", range=(10, 8192), default=50)
    auto_srate_cv = VirtualParameter("auto_srate", accepted_values=("ON", "OFF"))
    pps_cv = VirtualParameter(
        name="pps",
        range=(0.1, 8192.0),
        default=256.0,
        no_init=True,
        hidden=True,
    )

    def __init__(
        self,
        speed: float | Decimal = 1.0,
        sampling_rate: int | Literal["auto"] = "auto",
        **kwargs,
    ):
        self.auto_srate = "ON" if sampling_rate == "auto" else "OFF"
        self._speed = Decimal(speed)
        rate = (
            self.compute_sampling_rate() if sampling_rate == "auto" else sampling_rate
        )
        self.time_step = Decimal(speed) / Decimal(rate)
        self.phase = Decimal("0.0")
        self.sync = 0
        self.window_size = 4
        self.smoothing = Decimal("0.1")
        self.last_sync_time = time.perf_counter()
        self.sync_intervals = deque(maxlen=self.window_size)
        self._subdiv = "1/1"
        super().__init__(target_cycle_time=1 / rate, **kwargs)

    @property
    def speed(self):
        return self._speed

    @speed.setter
    def speed(self, value):
        self._speed = Decimal(value)
        if self.auto_srate == "ON":
            self.pps = self.compute_sampling_rate()
        self.time_step = Decimal(value) / self.sampling_rate

    @property
    def sampling_rate(self):
        return Decimal(self.pps)

    @sampling_rate.setter
    def sampling_rate(self, value):
        self.pps = value
        self.time_step = Decimal(self.speed) / self.sampling_rate

    def current_preset(self, *args, **kwargs):
        d = super().current_preset(*args, **kwargs)
        d.pop("pps", None)
        return d

    def compute_sampling_rate(self):
        if self.speed <= 1:
            return 50  # we sample 50 point, enough as it's slow
        return int(self.speed * 20)  # we sample 20 times faster than the speed

    @property
    def subdiv(self):
        return self._subdiv

    @subdiv.setter
    def subdiv(self, value):
        if isinstance(value, (int, float, Decimal)):
            accepted_values = self.subdiv_cv.parameter.accepted_values
            value = accepted_values[int(value % len(accepted_values))]
        self._subdiv = value

    def generate_value(self, t, ticks) -> Any: ...

    def setup(self):
        return ThreadContext({"ticks": 0, "t": 0})

    @on(sync_cv, edge="rising")
    def on_sync(self, value, ctx):
        now = time.perf_counter()

        subdivision_factor = SUBDIVISIONS[self.subdiv]

        if self.last_sync_time is not None:
            interval = now - self.last_sync_time
            self.sync_intervals.append(interval)
            avg_interval = sum(self.sync_intervals) / len(self.sync_intervals)
            snap_frequency = (
                Decimal(1.0) / Decimal(avg_interval) * Decimal(subdivision_factor)
            )
            self.speed = snap_frequency

            # Estimated BPM for a quater note
            ctx.sync_bpm = float(60.0 / avg_interval)
        else:
            self.speed = Decimal(self._speed) * Decimal(subdivision_factor)
            ctx.sync_bpm = float(self._speed * 60)

        # Reset phase
        self.last_sync_time = now

    def main(self, ctx: ThreadContext):
        # Compute t using measured time
        elapsed = Decimal(time.perf_counter() - self.last_sync_time)
        t = (self.speed * elapsed + Decimal(self.phase)) % 1
        generated_value = self.generate_value(t, ctx.ticks)
        ctx.ticks += 1
        ctx.t = t
        return generated_value
