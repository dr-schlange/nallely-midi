import base64
import http.server
import io
import json
import os
import queue
import socket
import socketserver
import sys
import textwrap
import threading
import time
import traceback
from collections import ChainMap, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from inspect import isfunction
from itertools import zip_longest
from pathlib import Path
from reprlib import Repr
from textwrap import indent

from websockets import ConnectionClosed, ConnectionClosedError, InvalidMessage
from websockets.sync.server import serve

from nallely.distributed import NAME_LIMIT, NallelyWebsocketBus, NeuronExposer, name_me
from nallely.osc_bus import OSCBus

from ..core import (
    Int,
    Module,
    ParameterInstance,
    VirtualDevice,
    all_devices,
    all_links,
    connected_devices,
    get_virtual_device_classes,
    get_virtual_devices,
    midi_device_classes,
    no_registration,
    stop_all_connected_devices,
    virtual_devices,
)
from ..core.midi_device import MidiDevice, ModuleParameter
from ..utils import (
    StateEncoder,
    activate_logs,
    deactivate_logs,
    force_off_everywhere,
    get_my_ip,
    getlogger,
    load_modules,
)
from ..websocket_bus import (  # noqa, we keep it so it's loaded in this namespace
    WebSocketBus,
)
from .trevor_api import TrevorAPI

_SYSTEM_STDOUT = sys.stdout
_SYSTEM_STDERR = sys.stderr
_SYSTEM_STDIN = sys.stdin

TIMEOUT = 2
PORTS = [6788]

trevorlog = getlogger("TrevorBus")
nallelyfslog = getlogger("NallelyFS")


class IOCapture(io.StringIO):
    def __init__(self, send_message):
        super().__init__()
        self.send_message = send_message
        self.locals = threading.local()
        self.queues = {}
        self._lock = threading.RLock()

    def write(self, data):
        with self._lock:
            self.send_line_to_websocket(data)
            return super().write(data)

    def send_line_to_websocket(self, line):
        self.send_message({"command": "stdout", "line": line})

    def _ensure_queue(self):
        if not hasattr(self.locals, "stdin_queue"):
            q = queue.Queue()
            self.locals.stdin_queue = q
            self.queues[threading.get_ident()] = q
        return self.locals.stdin_queue

    def write_stdin(self, text, thread_id=None):
        if not text.endswith("\n"):
            text += "\n"
        if thread_id:
            q = self.queues.get(thread_id)
        else:
            q = self._ensure_queue()
        if q:
            q.put(text)

    def readline(self, *args, **kwargs):
        q = self._ensure_queue()
        # self.send_message(
        #     {"arg": threading.get_ident(), "command": "RuntimeAPI::addStdinWait"}
        # )
        self.send_message(
            {"command": "stdout", "line": f"<stdin:{threading.get_ident()}>"}
        )
        return q.get(block=True)

    def start_capture(self):
        sys.stdin = self
        sys.stdout = self
        sys.stderr = self

    def stop_capture(self):
        sys.stdin = _SYSTEM_STDIN
        sys.stdout = _SYSTEM_STDOUT
        sys.stderr = _SYSTEM_STDERR

    @contextmanager
    def capture(self):
        sys.stdin = self
        sys.stdout = self
        sys.stderr = self

        try:
            yield self
        finally:
            sys.stdin = _SYSTEM_STDIN
            sys.stdout = _SYSTEM_STDOUT
            sys.stderr = _SYSTEM_STDERR


def make_ccvalues():
    return defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))


@no_registration
class TrevorBus(VirtualDevice):
    forever = True

    def __init__(self, host="0.0.0.0", port=6788, **kwargs):
        from ..session import Session

        super().__init__(target_cycle_time=10, **kwargs)
        self.fs = None
        self.connected = defaultdict(list)
        self.server = serve(self.handler, host=host, port=port)
        self.exec_context = ChainMap(globals())
        self.trevor = TrevorAPI()
        self.session = Session(self, meta_env=self.exec_context)
        self.redirector = IOCapture(self.send_message)
        self.cc_update_interval = int(0.033e9)  # every X ns
        self.next_cc_update_time = time.perf_counter_ns() + self.cc_update_interval
        self.cc_update_package = defaultdict(make_ccvalues)
        self.cc_update_lock = threading.Lock()
        self.cc_flush_timer: threading.Timer | None = None
        self.refresh_websocket_bus(WebSocketBus())
        self.refresh_osc_bus(OSCBus())
        self.current_scan = None
        self.external_bus_register = {}
        self.external_services_register = {}

    def refresh_websocket_bus(self, ws=None):
        self.ws: WebSocketBus = self._refresh_bus(WebSocketBus, bus=ws)  # type: ignore

    def refresh_osc_bus(self, bus=None):
        self.osc: OSCBus = self._refresh_bus(OSCBus, bus=bus)  # type: ignore

    def _refresh_bus(self, cls, bus=None):
        if bus is None:
            for dev in get_virtual_devices():
                if isinstance(dev, cls):
                    bus = dev
                    break
        if bus is None:
            trevorlog.info(f"No {cls.NAME} to refresh/reconnect to")
            return
        bus.to_update = self
        bus.start()
        return bus

    @staticmethod
    def to_json(obj, **kwargs):
        return json.dumps(obj, cls=StateEncoder, **kwargs)

    def handler(self, client):
        path = client.request.path
        service_name = path.split("/")[1]
        connected_clients = self.connected[service_name]
        connected_clients.append(client)
        trevorlog.info(
            f"Connected on {service_name} [{len(connected_clients)} clients]"
        )
        try:
            # Send first full state with default values
            client.send(self.to_json(self.full_state(with_defaultvalues=True)))
            for message in client:
                self.handleMessage(client, message)
        except (ConnectionClosed, TimeoutError) as e:
            kind = (
                "crashed"
                if isinstance(e, (ConnectionClosedError, TimeoutError))
                else "disconnected"
            )
            trevorlog.info(f"Client {client} on trevor {kind}")
        finally:
            trevorlog.info(f"Disconnecting {client}")
            try:
                connected_clients.remove(client)
                trevorlog.info(
                    f"Connected on {service_name} [{len(connected_clients)} clients]"
                )
            except ValueError:
                pass

    def brodcast_full_state(self):
        for service_name, connected_clients in self.connected.items():
            trevorlog.info(
                f"Brodcasting full state on /{service_name} for {len(connected_clients)} clients"
            )
            for client in connected_clients:
                client.send(self.to_json(self.full_state(with_defaultvalues=True)))

    def setup(self):
        try:
            self.server.serve_forever()
        except InvalidMessage as e:
            trevorlog.error("Invalid message received, someone's scanning?")
        except Exception as e:
            trevorlog.error(f"Error while serving the trevor websocket server {e}")
        return super().setup()

    def stop(self, clear_queues=False):
        if self.running and self.server:
            self.server.shutdown()
        self.umount_nallelyfs()
        super().stop(clear_queues)

    def handleMessage(self, client, message):
        message = json.loads(message)
        cmd = message["command"]
        del message["command"]
        params = message
        res = getattr(self, cmd)(**params)
        if res:
            self.send_message(res)

    def send_message(self, message):
        connected_devices = self.connected["trevor"]
        for client in list(connected_devices):
            try:
                client.send(self.to_json(message))
            except (ConnectionClosed, TimeoutError) as e:
                try:
                    connected_devices.remove(client)
                    kind = (
                        "crashed"
                        if isinstance(e, (ConnectionClosedError, TimeoutError))
                        else "disconnected"
                    )
                    trevorlog.info(
                        f"Client {client} on trevor {kind} [{len(connected_devices)} clients]"
                    )
                except Exception:
                    pass

    def send_notification(self, status, message):
        self.send_message(
            {"status": status, "message": message, "command": "notification"}
        )

    def full_state(self, with_defaultvalues=False):
        snapshot = self.session.snapshot(
            spread_registered_services=True, save_defaultvalues=with_defaultvalues
        )
        if self.ws:
            snapshot["waiting_services"] = self.ws.services_in_waitingroom()
        if self.osc:
            if "waiting_services" in snapshot:
                snapshot["waiting_services"].extend(self.osc.services_in_waitingroom())
            else:
                snapshot["waiting_services"] = self.osc.services_in_waitingroom()

        exposed_services = defaultdict(list)
        snapshot["exposed_services"] = exposed_services
        for device, friend_ip in self.external_services_register.keys():
            exposed_services[device].append((name_me(friend_ip), friend_ip))
        snapshot["myname"] = name_me()
        return snapshot

    def random_preset(self, device_id):  # type: ignore
        self.trevor.random_preset(device_id)
        return self.full_state()

    def completion_request(self, requestId, expression):
        options = []
        if "." in expression:
            try:
                expression = ".".join(expression.split(".")[:-1])
                obj = eval(expression, globals(), self.exec_context)
                for var_name in dir(obj):
                    if var_name.startswith("_"):
                        continue
                    value = getattr(obj, var_name)
                    if isfunction(value):
                        kind = "function"
                    elif isinstance(value, type):
                        kind = "class"
                    else:
                        kind = "property"
                    boost = (
                        10
                        if isinstance(
                            obj,
                            (Int, ParameterInstance),
                        )
                        or issubclass(type(value), (Module,))
                        else 0
                    )
                    options.append(
                        {
                            "label": var_name,
                            "detail": f"({type(value).__name__})",
                            "type": kind,
                            "insertText": var_name,
                            "boost": boost,
                            # "documentation": "",
                        }
                    )

            except Exception as e:
                print(e)
                traceback.print_exc()

        return {"command": "completion", "requestId": requestId, "options": options}

    def save_code(self, code):
        self.session.save_code(code)
        return self.full_state()

    def execute_code(self, code):
        # with self.redirector.capture():
        self.redirector.start_capture()
        try:
            print(">>>", indent(code, "... ")[4:])
            self.trevor.execute_code_threaded(
                code, self.exec_context, lambda: self.redirector.stop_capture()
            )
        except SyntaxError as err:
            print(err, file=sys.stderr)
            self.send_message(
                {
                    "command": "error",
                    "details": {
                        "line": err.lineno,
                        "start_col": err.offset,
                        "end_col": err.end_offset,
                        "message": err.msg,
                    },
                }
            )
        except Exception as err:
            print(err, file=sys.stderr)
            _, _, tb = sys.exc_info()
            exc_info = traceback.extract_tb(tb)[-1]
            self.send_message(
                {
                    "command": "error",
                    "details": {
                        "line": exc_info.lineno,
                        "start_col": exc_info.colno,
                        "end_col": exc_info.end_colno,
                        "message": str(err),
                    },
                }
            )
        return self.full_state()

    def create_device(self, name):
        instance = self.trevor.create_device(name)
        self._setup_created_instance(instance)
        return self.full_state()

    def _setup_created_instance(self, instance):
        instance.to_update = self
        if isinstance(instance, MidiDevice):
            instance.on_midi_message = self.send_control_value_update
        else:
            instance.exception_handlers.append(self.exception_handler)

    def exception_handler(self, device, exception, trace):
        message = f"Exception caught on {device}: {exception}"
        trevorlog.error(f"{message}\n  -> pausing device")
        self.send_notification(status="error", message=message)
        self.send_message(self.full_state())

    def send_control_value_update(
        self, device: MidiDevice, msg, control: ModuleParameter | None
    ):
        if not control:
            # If we are here, the control is not bind in the system, so we don't send updates
            return
        with self.cc_update_lock:
            self.cc_update_package[device.uuid][device.uid()][control.section_name][
                control.name
            ] = msg.value
            now = time.perf_counter_ns()
            if now >= self.next_cc_update_time:
                flush_now = True
            else:
                flush_now = False
                if self.cc_flush_timer is None:
                    # the last value of a burst must reach the listener even if no other message follows
                    self.cc_flush_timer = threading.Timer(
                        (self.next_cc_update_time - now) / 1e9, self.flush_cc_updates
                    )
                    self.cc_flush_timer.daemon = True
                    self.cc_flush_timer.start()
        if flush_now:
            self.flush_cc_updates()

    def flush_cc_updates(self):
        with self.cc_update_lock:
            if self.cc_flush_timer is not None:
                self.cc_flush_timer.cancel()
            self.cc_flush_timer = None
            if not self.cc_update_package:
                return
            package = self.cc_update_package
            self.cc_update_package = defaultdict(make_ccvalues)
            self.next_cc_update_time = time.perf_counter_ns() + self.cc_update_interval
        self.send_message({"command": "RuntimeAPI::updateCCValues", "arg": package})

    def send_update(self, device=None):
        connected_devices = self.connected["trevor"]
        for client in list(connected_devices):
            try:
                client.send(self.to_json(self.full_state()))
            except (ConnectionClosed, TimeoutError) as e:
                try:
                    connected_devices.remove(client)
                    kind = (
                        "crashed"
                        if isinstance(e, (ConnectionClosedError, TimeoutError))
                        else "disconnected"
                    )
                    trevorlog.info(
                        f"Client {client} on trevor {kind} [{len(connected_devices)} clients]"
                    )
                except Exception:
                    pass

    def create_scaler(self, from_parameter, to_parameter, create):
        self.trevor.manage_scaler(from_parameter, to_parameter, create)
        return self.full_state()

    def set_scaler_parameter(self, scaler_id, parameter, value):
        self.trevor.set_scaler_parameter(scaler_id, parameter, value)
        return self.full_state()

    def make_link_bouncy(self, from_parameter, to_parameter, bouncy):
        self.trevor.make_link_bouncy(from_parameter, to_parameter, bouncy)
        return self.full_state()

    def mute_link(self, from_parameter, to_parameter, muted):
        self.trevor.mute_link(from_parameter, to_parameter, muted)
        return self.full_state()

    def set_link_velocity(self, from_parameter, to_parameter, velocity):
        self.trevor.set_link_velocity(from_parameter, to_parameter, velocity)
        return self.full_state()

    def set_link_extrazero(self, from_parameter, to_parameter, extra_zero):
        self.trevor.set_link_extrazero(from_parameter, to_parameter, extra_zero)
        return self.full_state()

    def reset_all(self):
        cleaner = self.trevor.reset_all()
        self.send_message(self.full_state())
        cleaner.join()
        self.refresh_websocket_bus(WebSocketBus())
        self.refresh_osc_bus(OSCBus())
        # return self.full_state()

    def associate_parameters(
        self, from_parameter, to_parameter, unbind, with_scaler=True
    ):
        self.trevor.associate_parameters(
            from_parameter, to_parameter, unbind, with_scaler
        )
        return self.full_state()

    def associate_midi_port(self, device, port, direction):
        self.trevor.associate_midi_port(device, port, direction)
        return self.full_state()

    def list_patches(self):
        cwd = Path.cwd()
        all_files = sorted(
            [file for file in cwd.rglob("*.nly") if file.is_file()],
            key=lambda file: file.stem.lower(),
        )

        return {
            "knownPatches": [f"{file}" for file in all_files],
        }

    def load_all(self, name):
        errors = self.session.load_all(name)
        if errors:
            self.send_message({"errors": errors})
        self.refresh_websocket_bus()
        self.refresh_osc_bus()
        return self.full_state()

    def save_all(self, name, save_defaultvalues=False):
        file = self.session.save_all(name, save_defaultvalues=save_defaultvalues)
        self.send_notification("ok", f"Patch saved in {file.absolute()}")

    def save_address(self, address, universe="memory", save_defaultvalues=False):
        address_file = self.session.save_address(
            address, universe=universe, save_defaultvalues=save_defaultvalues
        )
        self.send_notification(
            "ok",
            f"Patch saved at address 0x{address} in file {address_file.absolute()}",
        )

    def load_address(self, address, universe="memory"):
        errors = self.session.load_address(address, universe=universe)
        if errors:
            self.send_message({"errors": errors})
        self.refresh_websocket_bus()
        self.refresh_osc_bus()
        return self.full_state()

    def clear_address(self, address, universe="memory"):
        self.session.clear_address(address, universe=universe)
        self.get_used_addresses(universe=universe)

    def save_address_metadata(self, address, name, color, description):
        self.session.save_metadata(address, name, color, description)
        self.get_used_addresses()
        self.send_notification(
            "ok",
            f"Metadata address 0x{address} saved",
        )

    def get_used_addresses(self, universe="memory"):
        addresses = self.session.get_used_addresses(universe=universe)
        self.send_message({"command": "RuntimeAPI::setUsedAddresses", "arg": addresses})

    def resume_device(self, device_id, start):
        self.trevor.resume_device(device_id, start)
        return self.full_state()

    def pause_device(self, device_id, start):
        self.trevor.pause_device(device_id, start)
        return self.full_state()

    def set_virtual_value(self, device_id, parameter, value):
        if parameter == "set_pause":
            if int(value) > 0:
                return self.pause_device(device_id, None)
            else:
                return self.resume_device(device_id, None)
        self.trevor.set_virtual_value(device_id, parameter, value)
        return self.full_state()

    def delete_all_connections(self):
        self.trevor.delete_all_connections()
        return self.full_state()

    def kill_device(self, device_id):
        self.trevor.kill_device(device_id)
        return self.full_state()

    def force_note_off(self, device_id):
        self.trevor.force_note_off(device_id)
        return self.full_state()

    def start_capture_io(self, device_or_link=None):
        if device_or_link:
            try:
                device = self.trevor.get_device_instance(device_or_link)
                device.debug = True
            except Exception:
                try:
                    link = all_links()[device_or_link]
                    link.debug = True
                except Exception:
                    trevorlog.error(f"Couldn't find {device_or_link}")
        self.redirector.start_capture()

    def stop_capture_io(self, device_or_link=None):
        if device_or_link:
            try:
                device = self.trevor.get_device_instance(device_or_link)
                device.debug = False
            except Exception:
                try:
                    link = all_links()[device_or_link]
                    link.debug = False
                except Exception:
                    trevorlog.error(f"Couldn't find {device_or_link}")
        self.redirector.stop_capture()

    def send_stdin(self, thread_id, text):
        self.redirector.write_stdin(text, thread_id=thread_id)

    def fetch_class_code(self, device_id):
        try:
            device = self.trevor.get_device_instance(device_id)
            class_code = self.session.meta_trevor.fetch_class_code(device)
            self.send_message(
                {"arg": class_code, "command": "RuntimeAPI::setClassCode"}
            )
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")

    def get_class_code(self, device_id):
        try:
            device = self.trevor.get_device_instance(device_id)
            class_code = self.session.meta_trevor.get_class_code(device)
            self.send_message(
                {"arg": class_code, "command": "RuntimeAPI::setClassCode"}
            )
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")

    def compile_inject(self, device_id, class_code, commit=False):
        activate_logs()
        try:
            device = self.trevor.get_device_instance(device_id)
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")
            return
        try:
            self.session.meta_trevor.object_centric_compile_inject(
                device, class_code, commit=commit
            )
            self.send_notification(
                "ok",
                f"Code for class {device.__class__.__name__} compiled, and instance {device_id} have been migrated",
            )
        except Exception as e:
            self.send_notification(
                "error",
                f"Error while compiling/injecting {device.__class__.__name__}",
            )
            print(e)
        deactivate_logs()
        return self.full_state()

    def compile_inject_save(self, device_id, class_code, force_name=None, commit=False):
        activate_logs()
        try:
            device = self.trevor.get_device_instance(device_id)
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")
            return
        try:
            self.session.meta_trevor.compile_save_new_class(
                device, class_code, force_name, commit=commit
            )
            # TODO: migrate all instances but need a stronger hot-patch for structural changes
            self.send_notification(
                "ok",
                f"Code for class {device.__class__.__name__} compiled, and instance {device_id} have been migrated",
            )
            self.get_class_code(device_id)
        except Exception as e:
            self.send_notification(
                "error",
                f"Error while compiling/injecting {device.__class__.__name__}",
            )
            print(e)
        deactivate_logs()
        return self.full_state()

    def create_new_vdev(self, name):
        instance = self.session.create_new_vdev(
            name, setup_callback=self._setup_created_instance
        )
        self.get_class_code(instance.uuid)
        return self.full_state()

    def set_parameter_value(self, device_id, section_name, parameter_name, value):
        self.trevor.set_parameter_value(device_id, section_name, parameter_name, value)
        return self.full_state(with_defaultvalues=True)

    def set_device_channel(self, device_id, channel):
        self.trevor.set_device_channel(device_id, channel)
        return self.full_state()

    def fetch_path_infos(self, filename):
        details = self.session.extract_infos(filename)
        self.send_message({"command": "RuntimeAPI::setPatchDetails", "arg": details})

    def all_virtual_schemas(self):
        schemas = self.trevor.all_virtual_schemas()
        self.send_message(
            {"command": "TrevorAPI::setAllVirtualDeviceSchemas", "arg": schemas}
        )

    def create_devices(self, device_classes):
        devices = self.trevor.create_devices(device_classes)
        for instance in devices:
            instance.to_update = self
            if isinstance(instance, MidiDevice):
                instance.on_midi_message = self.send_control_value_update
        return self.full_state()

    def unregister_service(self, bus_id, service_name):
        try:
            bus = self.trevor.get_device_instance(bus_id)
            unregister_service = getattr(bus, "unregister_service", None)
            if unregister_service:
                unregister_service(service_name)
        except Exception:
            trevorlog.error(f"Couldn't find bus {bus_id}")
        return self.full_state()

    def scan_for_friends(self, force=False):
        if self.current_scan is not None:
            return

        self.current_scan = {}

        def check_port(ip, port):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(TIMEOUT)
                    if s.connect_ex((ip, port)) == 0:
                        pseudo_key = base64.b64encode(os.urandom(16)).decode("utf-8")
                        header = (
                            f"GET / HTTP/1.1\r\n"
                            f"Host: {ip}\r\n"
                            f"Upgrade: websocket\r\n"
                            f"Connection: Upgrade\r\n"
                            f"Sec-WebSocket-Key: {pseudo_key}\r\n"
                            f"Sec-WebSocket-Version: 13\r\n"
                            f"\r\n"
                        )
                        s.sendall(header.encode("utf-8"))
                        response = s.recv(1024)
                        if b"101" not in response:
                            return
                        # Send a masked WebSocket close frame (status 1000)
                        mask = os.urandom(4)
                        payload = b"\x03\xe8"  # status 1000
                        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
                        s.sendall(b"\x88\x82" + mask + masked)
                        try:
                            s.recv(128)
                        except Exception:
                            pass
                        trevorlog.info(f"Friend found: {ip}:{port}")
                        assert self.current_scan is not None
                        self.current_scan[ip] = (name_me(ip), port)
                        # self.current_scan[name_me(ip)] = (ip, port)
            except Exception as e:
                trevorlog.error(f"Error while scanning friends {e}")

        my_ip = get_my_ip()
        if my_ip is None:
            self.send_message({"command": "GeneralAPI::setOnlineFriends", "arg": []})
            if force:
                return []
        else:
            prefix = ".".join(my_ip.split(".")[:-1])
            try:
                with ThreadPoolExecutor(max_workers=100) as executor:
                    for i in range(1, 255):
                        ip = f"{prefix}.{i}"
                        for port in PORTS:
                            if ip == my_ip:
                                trevorlog.info(
                                    f"Friend found: {ip}:{port}  (This is us!)"
                                )
                                self.current_scan[ip] = (name_me(ip), port)
                                continue
                            executor.submit(check_port, ip, port)
                    # for port in PORTS:
                    #     executor.submit(check_port, "localhost", port)
            except Exception:
                pass
            result = self.current_scan
            self.current_scan = None
            self.send_message(
                {"command": "GeneralAPI::setOnlineFriends", "arg": result}
            )
            if force:
                return result

    def expose_neuron(self, device_id, friend_ip):
        try:
            device = self.trevor.get_device_instance(device_id)
            trevorlog.info(
                f"Exposing {device.uid()} to {name_me(friend_ip)} ({friend_ip})"
            )
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")
            return self.full_state()

        if friend_ip not in self.external_bus_register:
            # We hardcode the port at the moment, later it will be dynamic and allocated by the session
            # websocket bus ports will grow from 6789 ->
            # osc bus port will grow from 6787 <-
            # this will avoid collisions
            bus = NallelyWebsocketBus(address=f"{friend_ip}:6789")
            self.external_bus_register[friend_ip] = bus
        else:
            bus = self.external_bus_register[friend_ip]

        if not isinstance(device, VirtualDevice):
            msg = f"Non virtual devices exposition (like {device.uid()}) is not yet supported"
            self.send_notification(
                "error",
                msg,
            )
            trevorlog.error(f"{msg}")
            return

        service_key = (device.uuid, friend_ip)
        if service_key not in self.external_services_register:
            self.external_services_register[service_key] = NeuronExposer(
                neuron=device, bus=bus
            )
        else:
            msg = f"Device {device.uid()} is already exposed to {name_me(friend_ip)} ({friend_ip})"
            self.send_notification(
                "warning",
                msg,
            )
            trevorlog.warning(f"{msg}")
            return

        return self.full_state()

    def unexpose_neuron(self, device_id, friend_ip):
        try:
            device = self.trevor.get_device_instance(device_id)
            trevorlog.info(
                f"Exposing {device.uid()} to {name_me(friend_ip)} ({friend_ip})"
            )
        except Exception:
            trevorlog.error(f"Couldn't find {device_id}")
            return self.full_state()

        service_key = (device.uuid, friend_ip)
        if service_key not in self.external_services_register:
            return self.full_state()

        service = self.external_services_register[service_key]
        service.dispose()
        del self.external_services_register[service_key]

        return self.full_state()

    def clone_device(
        self,
        device_id,
        pause_device=False,
        start_clone=True,
        with_links=True,
        suicide=False,
    ):
        self.trevor.clone_device(
            device_id,
            pause_device=pause_device,
            start_clone=start_clone,
            with_links=with_links,
            suicide=suicide,
        )
        return self.full_state()

    def mount_nallelyfs(self, mountpoint):
        if mountpoint is None:
            nallelyfslog.error("Mountpoint cannot be None")
            return "MISSING MOUNTPOINT"

        from ..fs.nallelyfs import init_nallelyfs

        if self.fs is None:
            self.fs = init_nallelyfs(mountpoint, self.session)
            self.fs.start()
            return "OK"
        return f"ALREADY MOUNTED ON {self.fs.mountpoint}"

    def umount_nallelyfs(self):
        if self.fs is None:
            nallelyfslog.error("Not mounted...")
            return "NOT MOUNTED"
        self.fs.stop()
        self.fs = None
        return "OK"


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller"""
    if hasattr(sys, "_MEIPASS"):
        # Running in PyInstaller bundle
        base_path = Path(sys._MEIPASS)  # type: ignore
    else:
        # Running in normal python environment
        base_path = Path().cwd()

    return base_path / relative_path


class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        accept = self.headers.get("Accept-Encoding", "")
        path = Path(self.translate_path(self.path))
        gz_path = path.with_suffix(f"{path.suffix}.gz")

        if "gzip" in accept and gz_path.exists():
            ctype = self.guess_type(path)
            data = gz_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        super().do_GET()


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


class HTTPServerThread:
    def __init__(self, directory: Path, port: int = 3000):
        self.directory = directory
        self.port = port
        self.httpd = None
        self.thread = None

    def start(self):
        handler = lambda *args, **kwargs: SilentHandler(
            *args, directory=str(self.directory.resolve()), **kwargs
        )
        self.httpd = ReusableTCPServer(("0.0.0.0", self.port), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever)
        self.thread.daemon = True
        self.thread.start()

    def shutdown(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()

    def join(self):
        if self.thread:
            self.thread.join()

    def stop(self):
        self.shutdown()
        self.join()


def trevor_infos(header, loaded_paths, init_script, ui):
    info = f"{header}\n"
    if ui:
        info += "  * Trevor-UI running on http://localhost:3000\n"
    info += f"  * init script = {init_script.resolve().absolute() if init_script else None}\n"
    info += "  * Loaded paths\n"
    for p in loaded_paths:
        info += f"    - {p.resolve().absolute()}\n"
    info += "  * Known device classes\n"
    for device in [*midi_device_classes, *get_virtual_device_classes()]:
        info += f"    - {device.__name__}\n"
    devices = all_devices()
    info += f"  * Connected/existing devices [{len(devices)}]\n"
    if devices:
        for device in all_devices():
            info += f"    - {device.uid()} <{device.__class__.__name__}>"
            if isinstance(device, VirtualDevice) and device.paused:
                info += " [paused]"
            info += "\n"

    return info


def start_trevor(
    include_builtins,
    loaded_paths=None,
    init_script: Path | None = None,
    serve_ui=None,
    include_experimental=None,
    address=None,
):
    httpserver = None
    trevor = None
    try:
        if serve_ui:
            httpserver = HTTPServerThread(resource_path("trevor-ui"))
            httpserver.start()
            print(
                "Trevor-UI running on http://localhost:3000 or http://127.0.0.1:3000...\n"
            )
        if include_builtins:
            from ..devices import NTS1, Minilogue  # noqa, we include them

        if include_experimental:
            from ..experimental import (
                InstanceCreator,  # noqa we include the experimental devices
                RandomPatcher,  # noqa we include the experimental devices
            )
            from ..lisa import LISA, Lisa, LisaHR  # noqa

        loaded_paths = loaded_paths or []
        load_modules(loaded_paths)
        if init_script and init_script.suffix == ".py":
            code = init_script.read_text(encoding="utf-8")
            exec(code)

        trevor = TrevorBus()
        trevor.start()
        if init_script and init_script.suffix == ".nly":
            # trevor.session.load_all(init_script)
            trevor.load_all(init_script)
        if address:
            trevor.load_address(address)
        trevor.brodcast_full_state()
        _trevor_menu(loaded_paths, init_script, trevor, serve_ui)
        print("Shutting down...")
    finally:
        if httpserver:
            print("Shutting down Trevor-UI...")
            httpserver.stop()
        for device in connected_devices:
            device.all_notes_off()
            device.force_all_notes_off(10)
        stop_all_connected_devices()
        if trevor:
            trevor.stop()


def launch_standalone_script(
    include_builtins, loaded_paths=None, init_script=None, include_experimental=None
):
    try:
        if include_builtins:
            from ..devices import NTS1, Minilogue  # noqa, we include them

        if include_experimental:
            from ..experimental import (  # noqa, we include the experimental devices
                InstanceCreator,
                RandomPatcher,
            )

        loaded_paths = loaded_paths or []
        load_modules(loaded_paths)

        if init_script:
            code = init_script.read_text(encoding="utf-8")
            exec(code, globals(), globals())

        _trevor_menu(loaded_paths, init_script)
    finally:
        for device in connected_devices:
            device.all_notes_off()
        stop_all_connected_devices()


def _trevor_menu(loaded_paths, init_script, trevor_bus=None, trevor_ui=None):
    try:
        import readline  # type: ignore

        def make_completer(vocabulary):
            def completer(text, state):
                options = [
                    word for word in vocabulary if word.lower().startswith(text.lower())
                ]
                if state < len(options):
                    return options[state]
                return None

            return completer

        cmds = ("q", "?", "f", "ff", "forth", "s", "sc", "i", "k", "logson", "logsoff")

        readline.set_completer(make_completer(cmds))
        readline.parse_and_bind("tab: complete")

        from ..forth.shell import ForthShell

        shell = ForthShell(boot=False, populate=True)

        elprint = _print_with_trevor if trevor_bus else print
        while (
            q := input(
                "Press 'q' to stop the session/script, press enter to display infos, press ? to display menu...\n> "
            )
        ) != "q":
            q = q.strip()
            if not q:
                elprint(
                    trevor_infos(
                        "[TREVOR]" if trevor_bus else "[INFO]",
                        loaded_paths,
                        init_script,
                        trevor_ui,
                    )
                )
            elif q == "?":
                menu = (
                    "[MENU]\n"
                    "   i: inspect a virtual or MIDI device\n"
                    "   k: stop (kill) a virtual or MIDI device\n"
                    "   q: stop the script\n"
                    "   f: force all notes off on connected all MIDI devices\n"
                    "   ff: force all notes off on all MIDI devices of any channel of any MIDI port\n"
                    "   s: get some stats\n"
                    "   sc: scan for friends!\n"
                    "   forth: start a Forth REPL populated with the current running session\n"
                    "   logs: show the logs\n"
                    "   logs-flush: flushes the logs\n"
                )
                elprint(menu)
            elif q == "ff":
                print(
                    "Forcing note off on all channels of all existing MIDI output ports"
                )
                force_off_everywhere(verbose=True)

            elif q == "f":
                for device in connected_devices:
                    device.force_all_notes_off(10)
            elif q == "s":
                print("Fresh stats out of the oven")
                print(f" * Devices {len(connected_devices) + len(virtual_devices)}")
                print(f"   - MIDI devices {len(connected_devices)}")
                print(f"   - Virtual devices {len(virtual_devices)}")
                print(f" * Patches {len(all_links())}")
            elif q == "k":
                menu = "[STOP DEVICE]\n"
                devices = [d for d in all_devices() if not isinstance(d, TrevorBus)]
                for num, device in enumerate(devices):
                    menu += f"   {num} - {device.uid()}\n"

                menu += "  enter - exit menu\n"
                elprint(menu)
                num = input("> ")
                if num != "":
                    num = int(num)
                    try:
                        print(f"Stopping {devices[num]}")
                        devices[num].stop()
                        if trevor_bus:
                            trevor_bus.send_update()
                    except IndexError:
                        print(f"There is no device {num}")
            elif q == "sc":
                if trevor_bus:
                    friends = trevor_bus.scan_for_friends(force=True)
                    if not friends:
                        print("There is no friend around :(")
                        return
                    print("There is some friends here!")
                    for friend_name, (friend_ip, friend_port) in friends.items():
                        local_us = friend_ip == "localhost"
                        us = get_my_ip() == friend_ip
                        flag = (
                            f"<-- this is{' local' if local_us else ''} us {'on the local network' if us else ''}"
                            if us or local_us
                            else ""
                        )
                        print(
                            f" * {friend_name.ljust(NAME_LIMIT)} ({friend_ip}:{friend_port})  {flag}"
                        )
            elif q == "p":
                from ..codegen.subgraph_to_code import gen_subgraph_code

                print(gen_subgraph_code(all_devices()).unparse())
            elif q == "forth":
                if not shell.booted:
                    shell.boot()
                shell.cmdloop()
            elif q == "logson":
                from ..utils import activate_logs

                activate_logs()

            elif q == "logsoff":
                from ..utils import deactivate_logs

                deactivate_logs()
            elif q == "i":
                menu = "[INSPECT DEVICE]\n"
                devices = list(all_devices())
                for num, device in enumerate(devices):
                    menu += f"   {num} - {device.uid()}\n"

                menu += "  enter - exit menu\n"
                elprint(menu)
                num = input("> ")
                if num != "":
                    num = int(num)
                    try:
                        device = devices[num]
                        print(f"Preset for {device.uid()}")
                        print(clirepr.repr(device.current_preset(conv_int=False)))
                        if trevor_bus:
                            trevor_bus.send_update()
                    except IndexError:
                        print(f"There is no device {num}")
    except (KeyboardInterrupt, EOFError):
        ...


def _print_with_trevor(text):
    # visiously copied from the internet https://www.asciiartcopy.com/ascii-dog.html
    trevor = (
        "╱▏┈┈┈┈┈┈▕╲▕╲┈┈┈\n"
        "▏▏┈┈┈┈┈┈▕▏▔▔╲┈┈\n"
        "▏╲┈┈┈┈┈┈╱┈▔┈▔╲┈\n"
        "╲▏▔▔▔▔▔▔╯╯╰┳━━▀\n"
        "┈▏╯╯╯╯╯╯╯╯╱┃┈┈┈\n"
        "┈┃┏┳┳━━━┫┣┳┃┈┈┈\n"
        "┈┃┃┃┃┈┈┈┃┃┃┃┈┈┈\n"
        "┈┗┛┗┛┈┈┈┗┛┗┛┈┈┈\n"
    )
    try:
        import os

        import psutil

        process = psutil.Process(os.getpid())
        mem_info = process.memory_info()

        trevor += f"Mem: {mem_info.rss / (1024 * 1024):.2f}Mo\n"
    except ModuleNotFoundError:
        ...

    split_trevor = trevor.split("\n")
    size = max(len(line) for line in split_trevor)
    indent = " " * size
    text = textwrap.indent(text, indent)
    split_text = text.split("\n")
    final = ""
    for t, m in zip_longest(split_trevor, split_text):
        t = t.ljust(size) if t else f"{indent}"
        m = m[size:] if m else ""
        final += f"{t}  {m}\n"
    print('  "Today I barked under the rain at a cat in a tree."')
    print(final[:-3])


class TrevorCLIRepr(Repr):
    def repr_Int(self, obj, level):
        return f"{int(obj):>3} - {str(obj)}"


clirepr = TrevorCLIRepr(indent="  ")
