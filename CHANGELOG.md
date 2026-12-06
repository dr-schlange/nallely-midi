# CHANGELOG

## Nallely v0.7.0 -- Tepezcohuite

### Features

* Midi devices have now their own parent thread
* Add stronger log conversion, and new asinh and exp conversion
* Add cybernetic neurone and synapse as new modules
* Add new tool to follow links and ports in the patching modal
* Add new tool to quickly debug/monitor ports on the fly
* Add new slider bar behavior for fine tuning (sliding on the left and right of the slider to add/remove decimals + slide up/down for incrementing/decrementing values). This feature was vibe-coded
* Selection of a link in the patching modal is not on a longpress instead of a click (less error prone)
* Add exposition of a running Nallely session as a POSIX filesystem
* Add first minimal forth implementation to control a running Nallely session (can be booted from the mounted FS or from the cli after launching a session, still experimental the Forth vocab is not yet frozen)
* Add log/log-flush commands in the cli after launching a session to display or flush the logs
* Add new diode-like behavior neuron
* Add new THAT (The Analog Thing) components simulator (integrator, comparator, multiplier, summer, inverter, coef/pots)
* Add possibility to set directly int values for pitchwheel
* Add possibility to declare some ports for MIDI devices as bipolar or unipolar, with a 16bits resolution (dedicated protocol) 
* Add new bipolar, unipolar knobs widgets in TrevorUI
* Add new LFO implementation under the name "LFOs" (tmp later it will be renamed as LFO and will be a breaking change)
* Add possibility to add "groups" when defining a VirtualDevice
* Add new rack rows (new interface and new way of patching ports/parameters together)
* Add zoom and zoom+ mode
* Add quick navigation between linked ports
* Add high resolution support for LISA (or any device implementing the HR protocol) over a dedicated USB serial port (HR protocol, 16 bits for CC and pitchwheel values), with clean reconnection, and throttled sending of values.
* Add LISA MIDI API described in a YAML file (`lisa-pico.yaml`), from which the Python API of the device is generated (standard and HR versions), including bipolar/unipolar declarations for the HR protocol
* Add LISA parameters for the stereo spread (`general.spread`, `general.spread_mode`), the sluggish mode, the per-wavetable phase ratio and phase offset, the write modes and indices, and the hard sync (requires LISA v0.3.0 or later)
* Add notes and pitchwheel support in the new rack interface
* Add new ConvutionFilter module
* Add new RingMod module
* Add new ComFilter module
* Add possibility to spawn a multiscope view from the debugger scope 
* All devices gain a "pps" port (port per seconds) which gives the possibility to change the neurone/module sleep time dynamically and fine tune them, especially for hybrid modules
* All devices gain a "timing" port (`sleep`, `deadline`, `catchup`, default `deadline`) to choose at run time how the loop waits between two ticks, and so how a device reacts to a loaded machine. The historical mode (prior to this version) was `sleep`, and can be set on all module/neuron at once, or per module/neuron.

### Fixes

* Modules/neurons which are suspended can precise their policy. With call to `self.sleep(suspended_policy="drop")`, the device ignores input received while suspended: the values are not put in the queue, instead they are dropped. This policy is interesting if the module is suspended for a long period and that inputs needs to be discarded.
* When queue pressure is > 80% drops temporarily 100 messages
* Fix name/ip attribution when there is no network
* Fix issue when a network bus attribute is set first without having been read before
* Fix multiple registration of conversion wrapper/property which also masked manually added properties in virtual devices
* Refactor/split some UI components
* Fix issue on Demultiplexer (bad value sent on port change)
* Fix potential memory leak when modules/neurons are killed
* Fix bad data still being in the queue after an exception is caught
* Fix highpass and bandpass filter in the MultipoleFilter
* Fix LISA panning and detune declared as unipolar instead of bipolar
* Fix LISA default and init values for unipolar and bipolar parameters
* Fix potential thread leak when a MIDI device cannot be found
* Fix Sequencer8 not sending the reset/no-note signal when changing step (direct link/patch from a step to a target port)
* Fix FlipFlop module

## Nallely v0.6.0 -- Tepezcohuite

### Features

* Add metadata support for addresses, let the possibility to set color, name and description for a dedicated address
* Add wavetable mix-level support for LISA
* Add new neuron that lets you convert a signal as continuous or ondemand
* Move session clear to a thread to give a snapier clear of the interface when used with TrevorUI
* Add flexible clone method on virtual devices
* Add possibility to disconnect all incoming/outgoing patches from a part or from the devices directly
* Add possibility to easily remove decimals for the drag input (eaiser to deal with precision dragging)
* Add experimental trigger schmitt neuron
* Add experimental smooth min/max neuron


### Fixes

* Fix interaction with the circular sliders
* Fix dropdown reversed symbols
* Fix right bar when patching a device and for proxy devices
* Fix issue with patch/link refresh
* Fix OSC bus taking time to shutdown

## Nallely v0.5.0 -- Tepezcohuite

### Features

#### New Member in the Family

* [LISA](https://github.com/dr-schlange/LISA) joined the family! LISA is a hardware digital synth based on [Vija v1.0.2](https://github.com/ledlaux/vija-pico-synth) which have been modified to propose:
  * a MIDI controller mode, 
  * a kinetic mode for the buttons (spring-damped feel buttons, customizable),
  * 4 dynamic live wavetables: you can stream your signals from Nallely to a dedicated wavetable and listen to the result while the wavetables are rewriten in live,
  * on the long run will be integrated also as external neuron via websocket (currently only via USB-MIDI). 
  You can control LISA from Nallely, stream waveforms to any of the 4 wavetables and cross-blend them (vector synth like) and use the physical buttons from LISA as MIDI controller to either enhance your own experience with LISA (remap function buttons to any parameter or parameters), or to control neurons in Nallely.

#### Neurons Improvements

* KeySplitter gains ability to either suppress or keep the last note yielded by a range
* Add experimental Universal Slope Generator in a Serge-style fashion (mostly LLM generated)
* Add experimental Smooth Stepped Generator in a Serge-style fashion (mostly LLM generated)
* Add experimentatl pure integrator
* Add experimental Laplace transformation
* Add experimental KineticShaper
* Add experimental Transistor
* Add experimental integration for [COMOL-1](https://github.com/DZeman23/COMOL-1-The-COBOL-Wavetable-Synthesizer) a COBOL Wavetable Synth
* Add a new curve/linear mode (default curve) on the ASDR neuron. It also lets the possibility to shape the curve independently for the attack, the decay and the release
* Add possibility to disable auto sampling rate (computed from speed) on the LFO
* Operator have now a lower and upper bound to be able to scale better
* `Envelope/Slew`, `VCA`, `MultipolFilter` becomes bipolar and start to migrate to the last version of the internal API
* Fix current step output in `Sequencer8`

#### TrevorUI and UX

* Add different precision handling on swipe fields for numbers in TrevorUI
* Add current value and local bound display in the 1D scope
* Add auto-refresh for XYScope (2D scope) and XYZScope (3D scope)
* Add a way of seeing pending widgets services (widgets that are not loaded, but for which there is a connection to in the current patch)

#### Internal API and Device Dev

* Add documentation about how to write neurons (virtual devices)
* Add new methods in neuron's reflexive API
  * Add methods to get incoming/outgoing links from a port
  * Add method to get incoming/outgoing links from a device
* Device hot-patch/hot-swap doesn't commit the new code by default
* Add "main" generation based on docstring spec

#### External Connectors

* Add [connector for Pharo Smalltalk dialect](https://github.com/dr-schlange/nallely-pharo): create your neurons in Pharo
* Add connector for Ruby (LLM generated)
* Add connector for Python, usefull to distribute behaviors over the network (LLM generated, manually modified)
* Add connector for C (LLM generated)
* Add first experimental connector for SuperCollider
* LLM makes it in Nallely, not as a dev, not as a contributor, but as a user:
  * Use LLMs (RAG) to build patches interactively
  * LLM/RAG can auto-register as an external neuron and monitor/debug patches
  * Add LLM/RAG oriented skill file with instruction to help you generate connector for your language to build external neurons and implement Trevor protocol

#### Network Buses

* Websocket bus now considers Float64 by default
* Add first OSCBus implementation, works using a similar protocol than the one for the WebSocketBus
* Add possibility to add/remove parameters dynamically for a registered service on the websocket bus (protocol expansion)
* Add rebinding of services registered to the websocket bus to other services registered on the websocket bus (extension of waiting room handling)

#### Distributed Behavior

* Add new service to detect running Nallely session on the local network
* Add distributed behavior between various Nallely sessions on the same local network
* Add possibility to expose virtual neurons (virtual devices) to remote session, thus exploiting remote machine to externalize computation
* Add possitiliby to switch session from TrevorUI

#### Core Model

* Add possibility to inject an extra 0 before or after a value changes on a link. This allows to reuse values that do not pass by 0 (e.g: pitch shifter, sequencer, etc) to be considered as a trigger for other neurons that requires a clear transition from 0 to non-0.
* Add auto-reconnection of MIDI devices when a connection is lost (reconnection on session snapshot)
* Add possibility to remove note-off or 0 on the MIDI keys -> MIDI keys and Neuron port -> MIDI keys patchs 
* Add support for multi-channels pitchwheel on a same device
* Add possibility to generate the python code that will recreate/clone a subset of a session graph (or full session graph) in the same state
* Introduction of a VRef element which represents a relationship between a virtual device and other devices (midi or virtual). This allows to properly save and allocate devices to another one and tie their lifecycles
* Fix LFO arithmetic

### Fix

* Fix imports during virtual module code generation
* Fix WebSocket Bus blocking when shutting down when too much information is still in the websockets buffers
* Fix output range for the operator module, from (0, 127) to (None, None) otherwise, scaler kicks in when we don't want
* Fix nan value interpretation and struct packing in the websocket bus
* Improve repository handling using Dulwich (speed up address save)
* Fix error with the stream capture class, stderr wasn't injected back properly after disconnection...
* Fix errors in the waveshaper (scaler ranges)
* Fix oscilloscope for smoother experience with less refresh
* Fix 2D oscilloscope for smoother experience with less refresh
* Fix 3D oscilloscope for smoother experience with less refresh and new rotation capability (touch instead of buttons)
* Fix oscilloscope widget reconnection on new remote host
* Fix value burst after a long sleep for random non-running threads
* Improve TrevorUI bundle size
* Fix logic saving a new class after a patch when opening the patch class first (eg. creating -> patching -> close the editor, repoen on the tmp instance -> save)
* Fix refresh logic between the terminal and code mirror
* Fix button size and orientation for the racks
* Fix wrong class overlay picked when a patch is reloaded


## Nallely v0.4.0 -- Tepezcohuite

### Features

* Change semantic for patch/links. Links can now be also polyphonic when originating from a MIDI synth source. When originating from a virtual module, they are monophonic by default (can be overriden from inside the module).
* Update js lib with new parameters to gain a flexible setup
* Add "force note off" button from UI (accessible in the right bar after clicking on the MIDI device, not a section)
* Add VIM mode for the code editor
* Add new modules:
  * "fine tuning" button that can transform non-integer values to a int MIDI value + pitchwheel value
  * webcam module (from localhost only at the moment)
  * audio module (first PoC, from localhost only at the moment)
  * gps module (from locahost only at the moment)
  * weird shift-register based on an auto-looping-modifying memory cells
  * js-based keyboard widget
  * generic "window" widget to embedd any site in an iframe
  * matrix-view widget (experimental) to be bound to any vdev to produce a matrix-based view
  * key splitter (split notes following 4 different programmable ranges)

### Fix

* Update size of some buttons
* Improve UI performances (still needs work)
* Avoid "set_pause" to be set by random preset generator
* Proxies appearing in the playground vdev list (should be handled better)
* Reset issue on 8-step sequencer
* Fix pitch shifter with new polyphonic semantic


## Nallely v0.3.0 -- Tepezcohuite

### Features

* Add new modules
  * Downscaler
  * DualRouter
  * Multiplexer
  * Demultiplexer

#### Fix

* Add welcome screen/message when running Nallely from the command line without any arguments
* Fix some double key registration in the UI
* Improve automatic completion for inputs/outputs for the docstring DSL
* Fix multiple imports copy when migrating an instance to a new class


## Nallely v0.2.1 -- Tepezcohuite

### Fix

* Fix labeling of controls on the GampadLike widget
* Fix indentation for the term rewriting system
* Fix unresponsive drag input on oscilloscopes

## Nallely v0.2.0 -- Tepezcohuite

### Features

#### Module user layer

* Add explicit support for [amsynth](https://github.com/amsynth/amsynth/) and any software MIDI synth
* Add program change support
* Add bank/preset loading priority
* Add new UI for virtual devices: devices are now looking more like modules in a modular synthesis rack
* Add drag and drop for modules in the mini rack system
* Add new modal to create multiple devices instances at once
* Add new control widgets:
  * XYPad
  * Pads
  * Sliders
  * Gamepad-like virtual controls
* Add new modules:
  * Mixer
  * Crossfade
  * Harmonic Generator
  * ThresholdGate
  * 16-step steps sequencer
  * 8-step flexible steps sequencer
  * experimental GB emulator
  * Voice Allocator
  * simple TuringMachine sequencer
  * Harmonizer
  * Euclidiant Sequencer
  * experimental Volume Mixer (based on key velocity)
  * Conveyor Line
  * experimental RAM broadcast module (allows patching observer/reactor patterns)
* Add edit mode for Sequencer8
* Sequencer8 steps are now not only input, but also output and yield their value on activation
* Add experimental keyboard support (for linux mainly)
* Add generic MIDI Bridge
* Improve ChordGenerator
* Add JS finger-tracking external device example
* Add possibility to unregister a service from the websocket bus
* Add new UI for MIDI ports I/O
* Add link velocity support
* Add back menu for MIDI devices in the right bar
* Add scaler range with drop down for target parameter with accepted values

#### Developer/Moduler developer layer

* Add exception handler for virtual devices
* Introduce >0, !=0 and round conversion policy
* Add `__post_init__(...)` hook for creating internal attributes for virtual devices
* Add dynamic class code generation (Smalltalk inspired)
* Add dynamic instances migrations (Smalltalk inspired)
* Add support for debugger (pdb/ipdb/...) and fake stdin redirected to the frontend
* Add support for hot-patching instances
* Add support for creating new virtual devices directly from the UI (Smalltalk inspired)
* Add support for codegeneration and versioning different versions of virtual devices
* Add support for "layers" (replacement of internal classes at run time), layers are versioned also
* Add better code editor support on mobile
* Add self-modifying decorator for module/virtual device auto-generator following the docstring
* Improve JS library for websocket connection
* Add kind of proxy support for virtual devices (mainly for the websocket bus): now each registered service on the websocket is shown as an independedent module
* Add code automatic code generator to generate the online doc for existing modules
* Add support for binary messages send by the websocket server
* Introduced a small system for fast doc typing in the editor (user-driven term-rewriting system based on recursive snippets)

### Bug fixes

* Fix missing conversion policy on SeqSwitch
* Fix multipel triggering of output when a value is sent from an external device
* Fix Bernouilli trigger
* Change clock divide interface
* Fix CSS horizontal display
* Fix scrolling + drag and drop for scope widgets and virtual device
* Fix links cleanup after a kill/stop of a device


## Nallely -- Tlitliltzin beta 1

### Features

* Add sample & hold module
* Add shift register module
* Add channel support for MIDI devices
* Add quantizer module
* Add clock module
* Add/fix LFO synchronization capabilities
* Add dangling ref detection when reloading a patch
* Add first documentation for the GUI (already a little bit obsolete... the GUI is evolving fast)
* Add auto sorting of ports when patching to have outputs/inputs presented more "in front" in the patching modal
* Add possibility to hide VirtualParameter if needed
* Add quick section/virtual device selection from the patching modal, you can now change the devices to patch without existing the patching modal
* Add indicators to mark with which other devices a selected device in the patching modal as relationship with
* Add first JS library to create external devices
* Add JS external device example that reads from the webcam and transmit signals to the running Nallely's session
* Patches are not directly clickable from inside the patching modal
* Devices have now a unique ID that is rehydrated when a patch is reload (enabling full patch traceability)
* Highlight incoming and outgoing patches when clicking on a patch
* Patch can now be individually muted
* Add comparator module
* Add new quick statistic command for the TUI when a session is running
* Add sequential switch module
* Add patch details display in the patch selection window
* Add experimental 3D explorer/view
* Add window detector module
* Add additionner/substractor/multiplicator, etc module (1 module providing the differente operations)
* Add boolean logical module (and/or/xor/nand, etc)
* Add bitwise logic module (&, |, ^, etc)
* Reify VirtualParameter to have automatic non-int conversion
* Reify VirtualParameter to have automatic conversion policies
* Add LowPass and HighPass filter module
* Add first Waveshaper module
* Add new internal API for automatic __init__ generation fromVirutalParameters
* Add ring counter module
* Add bit counter module with overflow
* Add bernouilli trigger module
* Add envelope follower/slew limiter
* Add latch module
* Add flip-flop module
* Add new patch save concept based on a versionned memory using git
* Add possibility to load an address from the command line
* Add experimental Delay (activated with the --experimental flag on the command line)
* Add chord generator module
* Add clock divider

### Bug fixes

* Fix eager sleep method for virtual devices
* Switch to perfcount_ns to have precise count
* Fix non draggeable widgets in some occasion
* Fix widget scrolling
* Fix patchs not being updated when DnD
* Fix missing synchronization between CC parameters in the rack and the one from the right settings panel
* Fix SVG canvas size for the patching device windows
* Reduce number of required div to display the interface
* Fix various bugs in the UI and in the way some values were rounded


## Nallely -- Ololiuhqui beta 6 Pre-release

* Add self.sleep(ms) method for virtual device which lets "sleep" the virtual device without blocking the virtual device thread, letting the virtual device receive and deal with inputs
* Refine internal API to let trigger multiple times multiple outputs
* Add possibility to directly start a session with a patch
* Add basic MIDI looper virtual device
* Add basic MIDI arpegiator virtual device
* Add Barnsley projector virtual device
* Add Morton encoder virtual device
* Add HenonProjector virtual device
* Add Lorenz Attractor virtual device
* Add Rossler attractor virtual device
* Add XY and XYX oscilloscope
* Add expand feature on XY and XYZ oscilloscope (2D and 3D)
* Add cyclic/linear mode for basic oscilloscope (1D)
* Add point mode and reset for 1D oscilloscope
* Fix reloading patches with dangling references
* Add first version of Behavioral testing using Gherkin features
* Add new experimental devices generated by LLMs
* Remove neutralino
* Add new basic Javascript/Typescript lib with examples to create and register external devices in JS/TS
* Fix issue with edge detection for virtual devices
* Add configuration for Roland S1
* Add configuration for Behringer Pro-VS mini
* Add configuration for Behringer JT-4000 micro
Assets
5

## Nallely -- Ololiuhqui beta 5

* Fix thread-safe implementation of "on" decorator
* Fix first miss trigger
* Pitch shifter made it to stable
* Fix issue with reloading patchs
* Add possility to select a dedicated output
* Add walker
* Fix issue with idle loop on virtual devices
* Add better support for links connections with bouncy links
* Fix issue with shared old param values
* Add modulo virtual device

## Nallely -- Ololiuhqui beta 4

* Fix callback compilation between keys and virtual ports
* Add experimental preliminary support for class browser
* Remove serialization of default values for midi devices
* Add option to force or not save of default values
* Add default pause/resume port for virtual devices
* Accomodate CSS for small devices
* Add new row for direct value feedback
* Add drag and drop for devices and widgets
* Add simple "switch" button for min max in scaler form
* Add distinction color on allocated sections
* Change font for an open-source one
* Add possibilitiy to set CC values from the interface
* Add phase, sync and polarity inversion for LFOs
* Refactor links and internal API to develop virtual devices
* Change from single serial input queue to a parallel input queue
* Introduce batching for CC value visualiation in frontend
* Add support for touchwheel

## Nallely -- Ololiuhqui beta 3

* Fix issue with reloading of the websocket bus
* Add possibility for external devices registered on the websocket bus to send values
* Add experimental flag to directly include experimental files
* Add notification system in Trevor
* Add quicksave
* Add special orientation for small devices
* Add automatic late-rebind of external service which send information on the websocket bus
* Stabilize potential leftovers when closing the websocket bus
* Fix missing scaler application on virtual <-> virtual connections
* Change orientation of labels in patching modal in portrait mode on small devices

## Nallely -- Ololiuhqui beta 2

* Change default websocketURL
* Change orientation on small devices (vertical to horizontal)
* Fix issue while reloading scaler values on the websocket bus
* Fix scaler as_int reloading
* Fix magnifing glass logger

## Nallely -- Ololiuhqui beta

* First official beta for v.0.0.1. The binaries have been built from github actions using pyinstaller. Tested on linux, but not tested for windows or macos.


Phases:

* Ololiuhqui    - first dreams
* Tlitliltzin   - transition
* Tepezcohuite  - towards a new universe
