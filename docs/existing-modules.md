# Nallely's Virtual Modules (Neurons) Documentation

This document centralize the various virtual modules (neurons) that exists in the system and provides a quick documentation to each device.

## Built-in Neurons

<details>
    <summary>ADSREnvelope: Simple envelope generator with attack, decay, sustain, release.</summary>


```
ADSR Envelope Generator

Simple envelope generator with attack, decay, sustain, release.
Generates an envelope from a gate:
  - when the gate is up -> triggers the envelope generation
  - when the gate is down -> closes the envelope

inputs:
* gate_cv [0, 1] !=0 <rising, falling>: Gate/control voltage input
* attack_cv [0.0, 1.0] init=0.1: Attack time control in seconds
* decay_cv [0.0, 1.0] init=0.2: Decay time control in seconds
* sustain_cv [0.0, 1.0] init=0.7: Sustain level control (0 -> 0%, 1 -> 100%)
* release_cv [0.0, 1.0] init=0.3: Release time control in seconds
* mode_cv [curve, linear]: Type of transition between the states, curve or linear
* attack_curve_cv [-6.0, 6.0] init=-4.0: Shapes the curve response of the attack in curve-mode
* decay_curve_cv [-6.0, 6.0] init=-4.0: Shapes the curve response of the attack in curve-mode
* release_curve_cv [-6.0, 6.0] init=-4.0: Shapes the curve response of the attack in curve-mode

outputs:
* output_cv [0, 1]: the generated envelope
* soa_cv [0, 1]: rise edge at start of attack
* sod_cv [0, 1]: rise edge at start of decay
* sos_cv [0, 1]: rise edge at start of sustain
* sor_cv [0, 1]: rise edge at start of release
* eoa_cv [0, 1]: rise edge at end of attack
* eod_cv [0, 1]: rise edge at end of decay
* eos_cv [0, 1]: rise edge at end of sustain
* eor_cv [0, 1]: rise edge at end of release

type: continuous
category: envelope-generator

```

</details>

<details>
    <summary>Arpegiator: No description/documentation</summary>

</details>

<details>
    <summary>BernoulliTrigger: No description/documentation</summary>

</details>

<details>
    <summary>BitCounter: No description/documentation</summary>

</details>

<details>
    <summary>Bitwise: No description/documentation</summary>

</details>

<details>
    <summary>ChordGenerator: No description/documentation</summary>

</details>

<details>
    <summary>Clock: Simple clock that produces a tick depending on a tempo (BPM) for various divisions.</summary>


```
Clock

Simple clock that produces a tick depending on a tempo (BPM) for various divisions.

inputs:
* tempo_cv [20, 600] init=120: Clock BPM
* play_cv [0, 1] init=0 >0: Control if the clock must be started or not (1 = start, 0 = stop).
                            By default, the clock is stopped.
* reset_cv [0, 1] >0 <rising>: Reset the clock to 0

outputs:
* lead_cv [0, 1]: quater note output
* div4_cv [0, 1]: /4 output (whole note)
* div2_cv [0, 1]: /2 output (half note)
* mul2_cv [0, 1]: x2 output (eighth note)
* mul4_cv [0, 1]: x4 output (sixteenth note)
* div3_cv [0, 1]: /3 output (1 tick all 3 quater notes)
* div5_cv [0, 1]: /5 output (1 tick all 5 quater notes)
* mul3_cv [0, 1]: x3 output (3 ticks per 1 quater note)
* mul5_cv [0, 1]: x5 output (5 ticks per 1 quater note)
* mul7_cv [0, 1]: x3 output (5 ticks per 1 quater note)

type: continuous
category: clock
meta: disable default output

```

</details>

<details>
    <summary>ClockDivider: </summary>


```
Clock Divider

inputs:
* trigger_cv [0, 1] >0 <rising>: Trigger the divider
* reset_cv [0, 1] >0 <rising>: Reset the internal count to 0
* mode_cv [gate, tick]: Choose between gate (square mode) or tick (short pulse)

outputs:
* div1_cv [0, 1]: /1 output -> usefull to get a gate from a clock
* div2_cv [0, 1]: /2 output
* div3_cv [0, 1]: /3 output
* div4_cv [0, 1]: /4 output
* div5_cv [0, 1]: /5 output
* div6_cv [0, 1]: /6 output
* div7_cv [0, 1]: /7 output
* div8_cv [0, 1]: /8 output
* div16_cv [0, 1]: /16 output
* div32_cv [0, 1]: /32 output

type: ondemand
category: clock
meta: disable default output

```

</details>

<details>
    <summary>CombFilter: CombFilter</summary>


```

CombFilter

inputs:
* input_cv [-1, 1] init=0: Input signal
* delay_cv [1, 512] init=64 <any>: Delay length in samples (M)
* alpha_cv [-0.99, 0.99] init=0.5: Feedback/feedforward gain
* mode_cv [0, 1] round init=1: 0=Feedforward (FIR), 1=Feedback (IIR)
* gain_cv [0.1, 10] init=1: Final output drive

outputs:
* output_cv [-1, 1]: Filter output

type: continuous
category: filter

```

</details>

<details>
    <summary>Comparator: </summary>


```
Simple comparator, comparing 2 sampled point at the time

inputs:
* a_cv [-1, 1] init=0 any: first signal
* b_cv [-1, 1] init=0 any: second signal
* comparator_cv [=, >, >=, <, <=, <>] init="=" any: second signal
* type_cv [ondemand, continuous] init="continuous": ondemand or continuous

outputs:
* output_cv [0, 1]: result of the comparison

type: hybrid
category: operator

```

</details>

<details>
    <summary>ConvolutionFilter: ConvolutionFilter</summary>


```

ConvolutionFilter

inputs:
# * %inname [%range] %options: %doc
* input_cv [-1, 1] init=0: Input signal
* ir_cv [-1, 1] init=0: Impulse response signal
* gain_cv [0.1, 100] init=1 : final gain
* ir_size_cv [65, 512] init=128 <any>: Impule response size
* freeze_ir_cv [0, 1] round : Freeze feeding of the IR buf

outputs:
# * %outname [%range]: %doc
* output_cv [-1, 1]: Filter output

type: continuous
category: filter
# meta: disable default output

```

</details>

<details>
    <summary>Crossfade: Dual crossfader, proposes 2 inputs and 2 outputs.</summary>


```
Dual crossfader

Dual crossfader, proposes 2 inputs and 2 outputs.

inputs:
* in0_cv [-1, 1] <any>: Input signal.
* in1_cv [-1, 1] <any>: Input signal.
* in2_cv [-1, 1] <any>: Input signal.
* in3_cv [-1, 1] <any>: Input signal.
* level_cv [0, 100] init=50 <any>: Crossfader level.
* type_cv [ondemand, continuous]: Choose between a ondemand or continuous value production.
                                  ondemand = value produced when reacting to an input only.
                                  continuous = value produced at the cycle speed of the module.

outputs:
* out0_cv [-1, 1]: The crossfaded signal for in0 and in1.
* out1_cv [-1, 1]: The filtered signal for in2 and in3.

type: ondemand, continuous
category: filter
meta: disable default output

```

</details>

<details>
    <summary>Demultiplexer: Demultiplexer</summary>


```

Demultiplexer

inputs:
# * %name [%range] %options: %doc
* input_cv [0, 127] <any>: input
* selector_cv [0, 7] round <both>: selector
* insert0_cv [OFF, ON]: send 0 on non triggering ports (exclusive output)

outputs:
# * %name [%range]: %doc
* out0_cv [0, 127]: out0
* out1_cv [0, 127]: out1
* out2_cv [0, 127]: out2
* out3_cv [0, 127]: out3
* out4_cv [0, 127]: out4
* out5_cv [0, 127]: out5
* out6_cv [0, 127]: out6
* out7_cv [0, 127]: out7

type: ondemand
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>Diode: Simple diode-like behavior</summary>


```

Simple diode-like behavior

inputs:
# * %inname [%range] %options: %doc
* input_cv [-1, 1] init=0 : normalized input
* n_cv [0.5, 2.5] init=2 : ideal factor
* I0_cv [0.05, 1] init=0.5 : inv sat current
* Vt_cv [0.005, 0.80] init=0.5 : thermical tension

outputs:
# * %outname [%range]: %doc
* output_cv [-1, 1]: normalized output

type: continuous
category: <category>
# meta: disable default output

```

</details>

<details>
    <summary>DownScaler: DownScaler</summary>


```

DownScaler

Splits a signal in 2 outputs, distributing alternating between the various outputs.

inputs:
* input_cv [0, 127] init=0 <any>: The input signal

outputs:
* out0_cv [0, 127]: First downscaled version
* out1_cv [0, 127]: Second downscaled version

type: ondemand
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>DualRouter: Routes 1 of 2 inputs to the output:</summary>


```
DualRouter

Routes 1 of 2 inputs to the output:
 * on a rising ede on selector,
 * or considering selector as an absolute selector (0 = route in0, 1 = route in1)

inputs:
# * %inname [%range] %options: %doc
* in0_cv [0, 127] <any>: input 1
* in1_cv [0, 127] <any>: input 2
* type_cv [toggle, absolute] round: toggle behavior or absolute
* selector_cv [0, 1] >0 <any, rising>: select input to deliver

outputs:
# * %outname [%range]: %doc

type: <ondemand | continuous>
category: <category>
# meta: disable default output

```

</details>

<details>
    <summary>EnvelopeSlew: Envelope Follower or Slew Limiter depending on the chosen type.</summary>


```
Envelope Follower & Slew Limiter

Envelope Follower or Slew Limiter depending on the chosen type.
The Envelope Follower tracks the amplitude of an input signal, producing a smooth envelope.
The Slew Limiter restricts how quickly the signal can change, smoothing rapid variations.

inputs:
* input_cv [-1, 1] <any>: Input signal.
* attack_cv [0, 99.99] init=50.0: Attack control in %.
* release_cv [0, 99.99] init=50.0: Release control in %.
* type_cv [envelope, slew]: Choose between Envelope Follower and Slew Limiter
* mode_cv [ondemand, continuous]: Choose between a ondemand or continuous value production.
                                  ondemand = value produced when reacting to an input only.
                                  continuous = value produced at the cycle speed of the module.

outputs:
* output_cv [-1, 1]: The filtered signal.

type: ondemand, continuous
category: filter

```

</details>

<details>
    <summary>EuclidianSequencer: </summary>


```
Basic Euclidian Sequencer

inputs:
* clock_cv [0, 1] >0 <rising>: Input clock
* length_cv [0, 128] init=8 round <any>: Sequence length
* hits_cv [0, 128] init=4 round <any>: Number of hits
* shift_cv [0, 127] init=0 round: Program the pattern shift
* trig_shift_cv [0, 1] >0 <rising>: Displace the pattern
* reset_cv [0, 1] >0 <rising>: Reset the sequence

outputs:
* trigger_out_cv [0, 1]: main output trigger
* gate_out_cv [0, 1]: main output gate
* step_out_cv [0, 1]: current number of step

type: ondemand
category: Sequencer
meta: disable default output

```

</details>

<details>
    <summary>FineTuneNote: FineTuneNote</summary>


```

FineTuneNote

inputs:
# * %inname [%range] %options: %doc
* input_cv [0, 127] <any>: main input
* slide_cv [0, 1] init=1 >0: if activated each pitch variation will not produce a new note on
* finetune_cv [0, 8191] init=2048 round: fine tune how the conversion for fraction should be handled (depends on your synth/preset)

outputs:
# * %outname [%range]: %doc
* note_out_cv [0, 127]: main note output (connect to the key of the synth)
* pitchwheel_out_cv [-8192, 8191]: main fine-tuned note (connect to the pitchwheel of the synth)

type: <ondemand | continuous>
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>FlipFlop: Simple flip flop implementation</summary>


```

Simple flip flop implementation

```

</details>

<details>
    <summary>Gate: No description/documentation</summary>

</details>

<details>
    <summary>HarmonicGenerator: No description/documentation</summary>

</details>

<details>
    <summary>Harmonizer: No description/documentation</summary>

</details>

<details>
    <summary>KeySplitter: Let's you route notes depending on ranges</summary>


```
KeySplitter

Let's you route notes depending on ranges

inputs:
# * %inname [%range] %options: %doc
* input_cv [0, 127] <any>: input notes
* range0_cv [0, 127] init=34: threshold for first note
* range1_cv [0, 127] init=64: threshold for second note
* range2_cv [0, 127] init=94: threshold for third note
* mode_cv [lastoff, keeplast]: should the module cut the
                               last value transmitted for a range
                               when another value enters and is yielded.

outputs:
# * %outname [%range]: %doc
* out0_cv [0, 127]: note output
* out1_cv [0, 127]: note output
* out2_cv [0, 127]: note output
* out3_cv [0, 127]: note output

type: <ondemand | continuous>
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>LFO: No description/documentation</summary>

</details>

<details>
    <summary>LFOs: Simple Low Frequency Oscillator</summary>


```
LFO

Simple Low Frequency Oscillator

inputs:
* waveform_cv [pulse, invert_sawtooth, random, smooth_random_exp, smooth_random_cosine, white_noise, half_wave_rectified_sine, sine, triangle, square, sawtooth]: Waveform of the main output
* speed_cv [0, 20] init=1 <any>: LFO speed (cycle per seconds)
* sync_cv [0, 1] init=0 <rising>: sync LFO speed (per second tick)
* pps_cv [50, 8192] init=256 <any>: number of points per seconds
* subdiv_cv [4/1, 2/1, 1/1, 1/2, 1/4, 1/8, 1/16, 1/32, 1/1t, 1/2t, 1/4t, 1/8t, 1/16t, 1/32t] init=1/1: sub-division when synced
* phase_cv [0, 1]: LFO phase
* lower_bound_cv [-1, 1] init=-1 <any>: lower bound the LFO can reach
* upper_bound_cv [-1, 1] init=1 <any>: upper bound the LFO can reach
* pulse_width_cv [0.01, 1] init=0.253: with of the pulse waveform

outputs:
* output_cv [-1, 1]: main LFO output
* sine_cv [-1, 1]: sine output
* triangle_cv [-1, 1]: triangle output
* square_cv [-1, 1]: square output
* sawtooth_cv [-1, 1]: sawtooth output

type: continuous
category: oscillator

```

</details>

<details>
    <summary>Latch: No description/documentation</summary>

</details>

<details>
    <summary>Logical: No description/documentation</summary>

</details>

<details>
    <summary>Looper: No description/documentation</summary>

</details>

<details>
    <summary>Mixer: Simple 4-in mixer.</summary>


```
Mixer

Simple 4-in mixer.

inputs:
* in0_cv [-1, 1] <any>: Input signal.
* in1_cv [-1, 1] <any>: Input signal.
* in2_cv [-1, 1] <any>: Input signal.
* in3_cv [-1, 1] <any>: Input signal.
* level0_cv [0, 100] init=50 <any>: Input signal level.
* level1_cv [0, 100] init=50 <any>: Input signal level.
* level2_cv [0, 100] init=50 <any>: Input signal level.
* level3_cv [0, 100] init=50 <any>: Input signal level.
* nums_cv [2, 4] init=2 round <any>: The number of input to consider.
* type_cv [ondemand, continuous]: Choose between a ondemand or continuous value production.
                                  ondemand = value produced when reacting to an input only.
                                  continuous = value produced at the cycle speed of the module.

outputs:
* output_cv [-1, 1]: The filtered signal.

type: ondemand, continuous
category: mixing

```

</details>

<details>
    <summary>Modulo: No description/documentation</summary>

</details>

<details>
    <summary>MultiPoleFilter: Multiple filters depending on a selected type of filter (lowpass, highpass, bandpass).</summary>


```
Multi Pole Filter

Multiple filters depending on a selected type of filter (lowpass, highpass, bandpass).


inputs:
* input_cv [-1, 1] <any>: Input signal.
* filter_cv [lowpass, highpass, bandpass]: The filter type (default=lowpass).
* mode_cv [cutoff, smoothing]: Choose between cutoff control or smoothing control.
* cutoff_cv [0.0, 3000.0] init=1.0: Control cutoff frequency.
* smoothing_cv [0.0, 1.0] init=0.1: Control smoothing factor.
* poles_cv [1, 4] init=1 round: Number of poles for the filter.
* reset_cv [0, 1] >0 <rising>: Reset all internal states.
* type_cv [ondemand, continuous]: Choose between a ondemand or continuous value production.
                                  ondemand = value produced when reacting to an input only.
                                  continuous = value produced at the cycle speed of the module.

outputs:
* output_cv [-1, 1]: The filtered signal.

type: ondemand, continuous
category: filter

```

</details>

<details>
    <summary>Multiplexer: Multiplexer</summary>


```

Multiplexer

inputs:
# * %name [%range] %options: %doc
* in0_cv [0, 127] <any>: input 0
* in1_cv [0, 127] <any>: input 2
* in2_cv [0, 127] <any>: input 3
* in3_cv [0, 127] <any>: input 4
* in4_cv [0, 127] <any>: input 5
* in5_cv [0, 127] <any>: input 6
* in6_cv [0, 127] <any>: input 7
* in7_cv [0, 127] <any>: input 8
* in8_cv [0, 127] <any>: input 9
* selector_cv [0, 7] init=0 round <both>: input selector

outputs:
# * %name [%range]: %doc
* out_cv [0, 127]: output

type: ondemand
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>Operator: Basic operator for point by point operations over 2 signals.</summary>


```
Operator

Basic operator for point by point operations over 2 signals.
Supported operations are: +, -, /, *, mod, min, max, clamp, pow


inputs:
* a_cv [-8192, 8192] init=0: left-hand operand
* b_cv [-8192, 8192] init=0: righ-hand operand
* operator_cv [+, -, /, *, mod, min, max, clamp, pow] <any>: Shapes the curve response of the attack in curve-mode
* type_cv [ondemand, continuous]: type of computation

outputs:
* output_cv [-8192, 8192]: result of the computation

type: hybrid
category: operator

```

</details>

<details>
    <summary>PitchShifter: Shifts a note from -48.0 to +48.0 semitones.</summary>


```
Pitch shifter
Shifts a note from -48.0 to +48.0 semitones.
Semi-tones can be decimal values, input can be also a decimal values, they are quantized later if needed.

inputs:
* input_cv [0, 127] <any>: the input note to shift (0-127)
* shift_cv [-48, 48] init=0 <both>: the amount of shift to apply (-48 to +48)
* mode_cv [continuous, ondemand]: pull or push

outputs:
* output_cv [0, 127]: the shifted note (0-127)

type: hybrid
category: pitch

```

</details>

<details>
    <summary>Quantizer: No description/documentation</summary>

</details>

<details>
    <summary>RingCounter: No description/documentation</summary>

</details>

<details>
    <summary>RingMod: RingMod</summary>


```

RingMod

inputs:
# * %inname [%range] %options: %doc
* input_cv [-1, 1] init=0 : Input signal
* carrier_cv [-1, 1] init=0 : Carrier signal
* drive_cv [0.1, 2] init=1 : Output signal drive
* mix_cv [0, 1] init=1 : Dry-wet mix

outputs:
# * %outname [%range]: %doc
* output_cv [-1, 1]: output

type: continuous
category: ringmod
# meta: disable default output

```

</details>

<details>
    <summary>SampleHold: Samples a value and hold it when the trigger input is rising.</summary>


```
Sample & Hold

Samples a value and hold it when the trigger input is rising.

inputs:
* input_cv [0, 127] <both>: Input signal
* trigger_cv [0, 1] >0 <rising>: Signal amplitude (0.0 -> 0%, 1.0 -> 100%)
* reset_cv [0, 1] >0 <rising>: Signal gain (default is 1.0)

outputs:
* output_cv [0, 127]: The sampled value

type: ondemand
category: modulation

```

</details>

<details>
    <summary>SeqSwitch: No description/documentation</summary>

</details>

<details>
    <summary>Sequencer: The sequencer can be started and stopped using the "play" port.</summary>


```
A simple 16-step sequencer with adjustable length.

The sequencer can be started and stopped using the "play" port.

inputs:
* trigger_cv [0, 1] >0 <rising>: Advance the sequencer by one step on each rising edge.
* length_cv [1, 16] init=16 round <any>: Set the length of the sequence (number of steps).
* play_cv [0, 1] >0 <rising, falling>: Control if the sequencer must be started or not (1 = start, 0 = stop).
                                              By default, the sequencer is stopped.
* reset_cv [0, 1] >0 <rising>: Reset the sequencer to the first step.
* step_cv [0, 15] round <any>: Set the current step of the sequencer (0-indexed).
* step0_cv [0, 127]: Set the output value of step 1.
* step1_cv [0, 127]: Set the output value of step 2.
* step2_cv [0, 127]: Set the output value of step 3.
* step3_cv [0, 127]: Set the output value of step 4.
* step4_cv [0, 127]: Set the output value of step 5.
* step5_cv [0, 127]: Set the output value of step 6.
* step6_cv [0, 127]: Set the output value of step 7.
* step7_cv [0, 127]: Set the output value of step 8.
* step8_cv [0, 127]: Set the output value of step 9.
* step9_cv [0, 127]: Set the output value of step 10.
* step10_cv [0, 127]: Set the output value of step 11.
* step11_cv [0, 127]: Set the output value of step 12.
* step12_cv [0, 127]: Set the output value of step 13.
* step13_cv [0, 127]: Set the output value of step 14.
* step14_cv [0, 127]: Set the output value of step 15.
* step15_cv [0, 127]: Set the output value of step 16.

outputs:
* current_step_cv [0, 15]: The current step of the sequencer (0-indexed).
* output_cv [0, 127]: The output value of the current step.
* trig_out_cv [0, 1]: A trigger signal that goes high when the sequencer advances to the next step.

type: ondemand
category: sequencer

```

</details>

<details>
    <summary>Sequencer8: The sequencer can be started and stopped using the "play" port</summary>


```
A simple 8-step sequencer with adjustable length and activable output.

The sequencer can be started and stopped using the "play" port
and by default all the outputs are active

inputs:
* prev_edit_step_cv [0, 1] >0 <rising>: Advance the sequencer edit index by one step on each rising edge.
* next_edit_step_cv [0, 1] >0 <rising>: Pull back the sequencer edit index by one step on each rising edge.
* input_cv [0, 127]: Input CV (not used in this module, reserved for future use).
* write_cv [0, 1] >0 <rising>: When high on a rising edge, writes the value of input_cv to the current edit step.
* trigger_cv [0, 1] >0 <rising>: Advance the sequencer by one step on each rising edge.
* length_cv [1, 8] init=8 round <any>: Set the length of the sequence (number of steps).
* play_cv [0, 1] init=1 >0 <rising, falling>: Control if the sequencer must be started or not (1 = start, 0 = stop).
                                              By default, the sequencer is started.
* reset_cv [0, 1] >0 <rising>: Reset the sequencer to the first step.
* set_step_cv [0, 7] round <any>: Set the current step of the sequencer (0-indexed).
* step0_cv [0, 127]: Set the output value of step 1.
* step1_cv [0, 127]: Set the output value of step 2.
* step2_cv [0, 127]: Set the output value of step 3.
* step3_cv [0, 127]: Set the output value of step 4.
* step4_cv [0, 127]: Set the output value of step 5.
* step5_cv [0, 127]: Set the output value of step 6.
* step6_cv [0, 127]: Set the output value of step 7.
* step7_cv [0, 127]: Set the output value of step 8.
* active0_cv [0, 1] init=1 >0: Set the output as active if >1.
* active1_cv [0, 1] init=1 >0: Set the output as active if >1.
* active2_cv [0, 1] init=1 >0: Set the output as active if >1.
* active3_cv [0, 1] init=1 >0: Set the output as active if >1.
* active4_cv [0, 1] init=1 >0: Set the output as active if >1.
* active5_cv [0, 1] init=1 >0: Set the output as active if >1.
* active6_cv [0, 1] init=1 >0: Set the output as active if >1.
* active7_cv [0, 1] init=1 >0: Set the output as active if >1.

outputs:
* current_step_cv [0, 7]: The current step of the sequencer (0-indexed).
* edit_step_cv [0, 7]: The current edit step index (0-indexed).
* output_cv [0, 127]: The output value of the current step.
* trig_out_cv [0, 1]: A trigger signal that goes high when the sequencer advances to the next step.

type: ondemand
category: sequencer

```

</details>

<details>
    <summary>ShiftRegister: No description/documentation</summary>

</details>

<details>
    <summary>SignalConverter: Converts a signal to a continuous or ondemand signal</summary>


```

Converts a signal to a continuous or ondemand signal

inputs:
# * %inname [%range] %options: %doc
* input_cv [-1, 1] init=0 <both>: input signal
* mode_cv [continuous, ondemand] init='continuous': conversion mode
* max_cv [-1, 1] init=1: Max value
* min_cv [-1, 1] init=-1: Min value

outputs:
# * %outname [%range]: %doc
* output_cv [-1, 1]: converted output

type: hybrid
category: converter
# meta: disable default output

```

</details>

<details>
    <summary>SuperShiftRegister: Weird shift register where inputs/outputs are outputs/inputs and which bubbles values back in a loops.</summary>


```
SuperShiftRegister

Weird shift register where inputs/outputs are outputs/inputs and which bubbles values back in a loops.

inputs:
# * %inname [%range] %options: %doc
# * io<num>_cv [0, 127]: io, in to write out to read
* trigger_cv [0, 1] >0 <rising>: trigger next step
* io0_cv [0, 127]: io, in to write out to read
* io1_cv [0, 127]: io, in to write out to read
* io2_cv [0, 127]: io, in to write out to read
* io3_cv [0, 127]: io, in to write out to read
* io4_cv [0, 127]: io, in to write out to read
* io5_cv [0, 127]: io, in to write out to read
* io6_cv [0, 127]: io, in to write out to read
* io7_cv [0, 127]: io, in to write out to read
* idx_cv [0, 7] round: index sequence
* length_cv [1, 8] init=8 round: length sequence

outputs:
# * %outname [%range]: %doc

type: <ondemand | continuous>
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>Switch: No description/documentation</summary>

</details>

<details>
    <summary>ThresholdGate: No description/documentation</summary>

</details>

<details>
    <summary>TuringMachine: </summary>


```
Simple Turing Machine Sequencer

inputs:
* trigger_cv [0, 1] >0 <rising>: Input clock
* mutation_cv [0, 1] init=0.5: Probability to mutate
* random_cv [0, 1] >0 <rising>: Random seed
* reset_cv [0, 1] >0 <rising>: Reset all to 0

outputs:
* out_main_cv [0, 1]: main output
* gate_out_cv [0, 1]: main output gate
* tape_out_cv [0, 255]: tape value output
* out0_cv [0, 1]: 1st bit value
* out1_cv [0, 1]: 2nd bit value
* out2_cv [0, 1]: 3rd bit value
* out3_cv [0, 1]: 4th bit value
* out4_cv [0, 1]: 5th bit value
* out5_cv [0, 1]: 6th bit value
* out6_cv [0, 1]: 7th bit value
* out7_cv [0, 1]: 8th bit value

type: ondemand
category: Sequencer
meta: disable default output

```

</details>

<details>
    <summary>VCA: Simple VCA implementation with gain</summary>


```
Voltage Controled Amplifier

Simple VCA implementation with gain

inputs:
* input_cv [-1, 1] <any>: Input signal
* amplitude_cv [0.0, 1.0] init=0.0 <any>: Signal amplitude (0.0 -> 0%, 1.0 -> 100%)
* gain_cv [1.0, 2.0] init=1.0: Signal gain (default is 1.0)

outputs:
* output_cv [-1, 1]: The amplified signal

type: ondemand
category: amplitude-modulation

```

</details>

<details>
    <summary>VScaler: Let's you scale signal from 0..127 to any output range.</summary>


```
Virtual Multi Scaler

Let's you scale signal from 0..127 to any output range.

inputs:
* in0_cv [0.0, 127.0] <any>: input 0
* in1_cv [0.0, 127.0] <any>: input 1
* min0_cv [0.0, 127.0]: min range input 0
* max0_cv [0.0, 127.0]: max range input 0
* min1_cv [0.0, 127.0]: min range input 1
* max1_cv [0.0, 127.0]: max range input 1

outputs:
* out0_cv [0.0, 127.0]: scaled values for input 0
* out1_cv [0.0, 127.0]: scaled values for input 1

type: ondemand
category: scaler

```

</details>

<details>
    <summary>VoiceAllocator: following multiple allocation algorithms.</summary>


```
Takes a flow of values and "split" it in multiple voices (allocate a voice)
following multiple allocation algorithms.

inputs:
* input_cv [0, 127] round <any>: Input flow of values
# * mode_cv [round-robin, unison, last note]: Choose voice allocation mode
# * steal_mode_cv [oldest, quietest, r-robin cont., last note]: Mode for the way the voice is stolen

outputs:
* out0_cv [0, 127]: 1st voice
* out1_cv [0, 127]: 2nd voice
* out2_cv [0, 127]: 3rd voice
* out3_cv [0, 127]: 4th voice

type: ondemand
category: Voices
meta: disable default output

```

</details>

<details>
    <summary>VolumeMixer: Uses velocity to simulate a volume control</summary>


```
Volume mixer

Uses velocity to simulate a volume control

inputs:
* inA_cv [0, 127] round <any>: input A
* volA_cv [0, 127] round <any>: volume A
* inB_cv [0, 127] round <any>: input B
* volB_cv [0, 127] round <any>: volume B
* inC_cv [0, 127] round <any>: input C
* volC_cv [0, 127] round <any>: volume C
* inD_cv [0, 127] round <any>: input D
* volD_cv [0, 127] round <any>: volume D

outputs:
* output_cv [0, 127]: the adjusted volume signal

type: ondemand
category: Volume

```

</details>

<details>
    <summary>Waveshaper: Modulate a signal waveform to reshape it.</summary>


```
Waveshaper

Modulate a signal waveform to reshape it.

inputs:
* input_cv [-5, 5] <any>: Input signal.
* mode_cv [linear, exp, log, sigmoid, fold, quantize]: Choose how to shape the input waveform.
* amount_cv [0, 1]: Dry/wet mix (0 = fully shaped, 1 = fully dry).
* symmetry_cv [-1.0, 1] init=0.0: Adjusts the balance between "positive" and "negative" portions of the reshaped waveform.
* bias_cv [0.0, 5.0]: Offsets the input signal before applying the shaping function.
* exp_power_cv [0.1, 50]: Controls the exponent used in the exponential shaping mode.
* log_scale_cv [1, 30]: Scales the input for the logarithmic shaping mode.
* sigmoid_gain_cv [0.5, 20]: Determines the steepness of the curve in sigmoid shaping mode.
* fold_gain_cv [0.5, 10]: Controls how strongly the input signal is folded in fold mode.
* quantize_steps_cv [2, 64]: Sets the number of discrete levels for the quantize shaping mode.
* type_cv [ondemand, continuous]: Choose between a ondemand or continuous value production.
                                  ondemand = value produced when reacting to an input only.
                                  continuous = value produced at the cycle speed of the module.

outputs:
* output_cv [-5, 5]: The reshaped signal.

type: ondemand, continuous
category: filter

```

</details>

<details>
    <summary>WindowDetector: </summary>


```
Window Detector, send a 1 when a value is between two other values

inputs:
* input_cv [-1, 1] init=0: input signal
* upperbound_cv [-1, 1] init=1: upper bound of the detection window
* upperbound_cv [-1, 1] init=-1: lower bound of the detection window
* type_cv [ondemand, continuous] init="continuous": ondemand or continuous


outputs:
* output_cv [0, 1]: result of the comparison



```

</details>



## Experimental Neurons

<details>
    <summary>BarnsleyProjector: No description/documentation</summary>

</details>

<details>
    <summary>BroadcastRAM8: Simple 8-slots piece of RAM that broadcast values of this slot when it's written.</summary>


```
8-slots Broadcast RAM

Simple 8-slots piece of RAM that broadcast values of this slot when it's written.

inputs:
* io0_cv [0, 127] <any>: Input/trigger/output 0
* io1_cv [0, 127] <any>: Input/trigger/Output 1
* io2_cv [0, 127] <any>: Input/trigger/Output 2
* io3_cv [0, 127] <any>: Input/trigger/Output 3
* io4_cv [0, 127] <any>: Input/trigger/Output 4
* io5_cv [0, 127] <any>: Input/trigger/Output 5
* io6_cv [0, 127] <any>: Input/trigger/Output 6
* io7_cv [0, 127] <any>: Input/trigger/Output 7
* mode_cv [previous, new, both]: Which value will be broacasted on a trigger
* trigger_cv [0, 1] >0 <rising>: Forces a global broadcast when triggered
* reset_cv [0, 1] >0 <rising>: Reset all RAM to 0

type: ondemand
category: delay
meta: disable default output

```

</details>

<details>
    <summary>BuddhabrotProjector: No description/documentation</summary>

</details>

<details>
    <summary>ConveyorLine: Stores input in a buffer then pass them one by one in a line trigger by trigger.</summary>


```
Conveyor line

Stores input in a buffer then pass them one by one in a line trigger by trigger.
Each input is processed once the previous input went down all the long the line

inputs:
* input_cv [0, 127] <any>: the input to store.
* trigger_cv [0, 1] >0 <rising>: trigger input consumption.
* buf_size_cv [1, 1000] init=20 round <any>: the buffer size.
* length_cv [1, 8] init=8 round <any>: the lenght of the line.
* reset_cv [0, 1] >0 <rising>: empty the buffer.

outputs:
* out0_cv [0, 127]: 1st position in the output line.
* out1_cv [0, 127]: 2nd position in the output line.
* out2_cv [0, 127]: 3rd position in the output line.
* out3_cv [0, 127]: 4th position in the output line.
* out4_cv [0, 127]: 5th position in the output line.
* out5_cv [0, 127]: 6th position in the output line.
* out6_cv [0, 127]: 7th position in the output line.
* out7_cv [0, 127]: 8th position in the output line.

type: ondemand
category: delay
meta: disable default output

```

</details>

<details>
    <summary>CyberneticNeuron: A generalized cybernetic actor neuron. It integrates inputs continuously.</summary>


```
Cybernetic Non-Linear Integrator with Patchable Avalanche and Fatigue

A generalized cybernetic actor neuron. It integrates inputs continuously.
Avalanche (positive feedback) and Fatigue (negative feedback) can be wired
internally (self-patch) or externally (from other neurons/sensors).

inputs:
* preset_cv [RS, IB, CH, FS, LTS, RZ] <any>: Neuron common profiles
* input_cv [0.0, 1.0] init=0.0: Raw incoming signal (sensors, webcam, or other nodes)
* input_gain_cv [0.0, 30.0] init=15.0: Input gain
* feedback_gain_cv [0.0, 50.0] init=25.0: Feedback gain
* fatigue_gain_cv [-50.0, 0.0] init=-25.0: Fatigue gain
* feedback_in_cv [-1.0, 1.0] init=0: Avalanche loop input (positive feedback)
* fatigue_in_cv [-1.0, 1.0] init=0: Fatigue/Inhibition input (negative feedback)
* a_cv [0.01, 0.1] init=0.02: Recovery variable time scale
* b_cv [0.05, 0.3] init=0.2: Recovery variable sensitivity to v
* c_cv [-75.0, -50.0] init=-65.0: After-spike reset voltage
* d_cv [0.05, 10.0] init=8.0: After-spike reset recovery value
* noise_cv [0.0, 1.0] init=0.0: Tiny continuous background drift
* freq_cv [512, 10000] init=1024 <any>: Refresh frequency

outputs:
* output_cv [-1.0, 1.0]: Continuous integrated voltage potential
* spike_out_cv [0.0, 1.0]: Sends a value when a spike occured

type: hybrid
category: cybernetic

```

</details>

<details>
    <summary>CyberneticSynapse: A generalized cybernetic actor synapse. It integrates on spike inputs</summary>


```
Cybernetic Synapse, the best module to connect a cybernetic neuron to another

A generalized cybernetic actor synapse. It integrates on spike inputs

inputs:
* spike_in_cv [0.0, 1.0]: Incoming spike
* weight_cv [-1.0, 1.0] init=0.0: Synaptic weight
* tau_cv [1.0, 5000.0] init=10.0: Leak time (in ms)

outputs:
* output_cv [-1.0, 1.0]: Continuous integrated voltage potential

type: hybrid
category: cybernetic

```

</details>

<details>
    <summary>Delay: No description/documentation</summary>

</details>

<details>
    <summary>HenonProjector: No description/documentation</summary>

</details>

<details>
    <summary>InstanceCreator: No description/documentation</summary>

</details>

<details>
    <summary>Integrator: A pure mathematical integrator for emergent</summary>


```

A pure mathematical integrator for emergent
non-determinism in async feedback loops.

inputs:
* input_cv [None, None] init=0.0: Integrator input in integrator unit
* initial_cv [None, None] init=0.0 <any>: Initial condition
* gain_cv [0.0, 100.0] init=1.0: Integrator gain
* reset_cv [0, 1.0] round: Reset integrator
* limits_cv [-1..1, unbound, leakage]: behavior when approaching limits
* leakage_factor_cv [0.0, 0.1] init=0.01: leakage factor

outputs:
* output_cv [-1, 1]: main output

type: continuous
category: math

```

</details>

<details>
    <summary>Inverter: Inverter</summary>


```

Inverter

inputs:
# * %inname [%range] %options: %doc
* in0_cv [None, None] <any>: inverter in0
* in1_cv [None, None] <any>: inverter in1
* in2_cv [None, None] <any>: inverter in2
* in3_cv [None, None] <any>: inverter in3

outputs:
# * %outname [%range]: %doc
* out0_cv [None, None]: inverter output 0
* out1_cv [None, None]: inverter output 1
* out2_cv [None, None]: inverter output 2
* out3_cv [None, None]: inverter output 3

type: <ondemand | continuous>
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>KineticShaper: Kinetic wave shaper based on an integrated Laplace transformation</summary>


```
Kinetic Shaper

Kinetic wave shaper based on an integrated Laplace transformation

inputs:
* input_cv [-1.0, 1.0]: transformation input
* drive_cv [-1, 1] init=1: scaling factor for now value
* momentum_cv [-1, 1] init=1: scaling factor for previous value
* inertia_cv [-1, 1] init=0: feedback coefficient
* rate_cv [0.001, 100] init=1: rate applied to the transformation result
* clipping_cv [soft_cubic, algebraic, clamp, tanh, linear]: type of behavior when reaching the range limit
* nonlinear_cv [off, on]: introduction of non-linearity factor before clipping
* reset_cv [0, 1] round <rising>: reset the transformation internal state

outputs:
* output_cv [-1.0, 1.0]: transformation output

type: hybrid
category: math

```

</details>

<details>
    <summary>Laplace: This neuron is a simple mathematical Laplace transformation applied</summary>


```
Simple Laplace transformation

This neuron is a simple mathematical Laplace transformation applied
following the equation:
    > out_now = (b0 * in_now) + (b1 * in_prev) - (a1 * out_prev)

inputs:
* input_cv [-1.0, 1.0]: transformation input
* b0_cv [-1, 1] init=1: scaling factor for now value
* b1_cv [-1, 1] init=1: scaling factor for previous value
* a1_cv [-1, 1] init=0: feedback coefficient
* gain_cv [0.001, 100] init=1: gain applied to the transformation result
* clipping_cv [soft_cubic, algebraic, clamp, tanh, linear]: type of behavior when reaching the range limit
* reset_cv [0, 1] round <rising>: reset the transformation internal state

outputs:
* output_cv [-1.0, 1.0]: transformation output

type: hybrid
category: math

```

</details>

<details>
    <summary>LorenzAttractor: Simple implementation of Lorenz Attractor equation using wall-clock time</summary>


```
Lorenz Attractor

Simple implementation of Lorenz Attractor equation using wall-clock time

inputs:
* sigma_cv [-20, 20] init=5:
* rho_cv [-50, 50] init=10:
* beta_cv [-5, 5] init=1:
* gain_cv [0.001, 100] init=1: gain applied to the transformation result
* tsleep_cv [0.1, 30] init=10: sleep time in ms between each step computation
* reset_cv [0, 1] round <rising>: reset the transformation internal state

outputs:
* x_cv [-30, 30]: x output
* y_cv [-30, 30]: y output
* z_cv [-60, 60]: z output

type: hybrid
category: math
meta: disable default output

```

</details>

<details>
    <summary>LorenzProjector: No description/documentation</summary>

</details>

<details>
    <summary>MandelbrotProjector: No description/documentation</summary>

</details>

<details>
    <summary>Morton: No description/documentation</summary>

</details>

<details>
    <summary>RandomPatcher: No description/documentation</summary>

</details>

<details>
    <summary>RosslerProjector: No description/documentation</summary>

</details>

<details>
    <summary>ScannedString: Scanned synthesis one dimentional string model</summary>


```
Scanned String

Scanned synthesis one dimentional string model

Physics update runs once every N (256) samples

inputs:
* stiffness_cv [0.0, 1.0] init=0.1 <any>: spring coupling constant k
* damping_cv [0.0, 1.0] init=0.01 <any>: energy loss d
* mass_cv [0.0, 2.0] init=1 <any>: element's mass
* restoring_cv [0, 1] init=0.01 <any>: spring constant to earth
* model_mode_cv [FILL, STREAM, FREEZE]: freeze model parameters
* hammer_cv [gauss, cos, triangle, square, free] <any>: hammer shape
* hammer_shape_cv [-1, 1] init=0 <any>: hammer shape streamed
* freeze_hammer_cv [OFF, ON]: freeze the streamed hammer shape
* excite_cv [0, 1] >0 <rising>: trigger a pluck at excite_pos
* excite_pos_cv [0, 255] init=127 round <any>: position on string to pluck (0-255)
* excite_amp_cv [-1.0, 1.0] init=0.8 <any>: amplitude of the pluck
* excite_width_cv [1, 64] init=22 round <any>: Gaussian width (std dev in samples) of the pluck
* retrigger_cv [OFF, ON]: Hard retrigger on excitation
* excite_on_change_cv [OFF, ON]: excites the model when pos/amp/width changes
* write_rate_cv [64, 4096] init=256 round <any>: Write rate in the table
* reset_cv [0, 1] init=0 round <rising>: resets

outputs:
* output_cv [-1.0, 1.0]: current string displacement sample

type: hybrid
category: synthesis

```

</details>

<details>
    <summary>Sminmax: Smooth min or smooth max equation</summary>


```

Smooth min or smooth max equation

inputs:
# * %inname [%range] %options: %doc
* a_cv [-1, 1] init=0: first input
* b_cv [-1, 1] init=0: second input
# * mode_cv [algebraic, weighted]: mode
* dist_k_cv [-2, 2] init=0.5: smoothing value for algebraic mode
* weighted_k_cv [-20, 20] init=10: smoothing value for weighted mode

outputs:
# * %outname [%range]: %doc
* weighted_out_cv [-1, 1]: weighted output
* algebraic_out_cv [-1.5, 1.5]: algebraic output

type: continuous
category: <category>
meta: disable default output

```

</details>

<details>
    <summary>SmoothSteppedGenerator: Serge SSG (Smooth & Stepped Generator)</summary>


```

Serge SSG (Smooth & Stepped Generator)

NOTE: mostly LLM Generated (and buggy)

inputs:
* input_cv [-10.0, 10.0] init=0.0 round: Rising-edge trigger input. Starts a new slope immediately
* trig_cv [0, 1] round <rising>: Trig input
* gate_cv [0, 1] <increase, decrease>: Gate input
* rate_cv [0.001, 10.0] init=0.5: Curve mode
* coupler_cv [-1.0, 1.0] init=0: Coupler amount
* noise_cv [ideal, rails, nonlinear]: Finer feedback computation introducing noise on some values

outputs:
* stepped_cv [-10.0, 10.0]: Stepped output
* smooth_cv [-10.0, 10.0]: Smooth output
* hot_cv [0, 1]: HOT output

type: continuous
category: function-generator
meta: disable default output

```

</details>

<details>
    <summary>THATCoefPot: </summary>


```
Coeficient-potentiometer

inputs:
* X_cv [-1, 1] init=0 <any>: entry 1 gain 1
* k_cv [0, 1] init=0.5 <any>: coeficient
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation

outputs:
* OUT_cv [-1, 1]: the normalized output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATComparator: </summary>


```
Comparator

inputs:
* A_cv [-1, 1] init=0 <any>: entry A gain 1
* B_cv [-1, 1] init=0 <any>: entry B gain 1
* sup_cv [-1, 1] init=0: > 0 entry
* inf_cv [-1, 1] init=0: <= 0 entry
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation

outputs:
* OUT_cv [-1, 1]: the normalized output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATControlPanel: </summary>


```
General control panel to control all the THAT instances from the patch at once

inputs:
* time_factor_integrators_cv [0.01, 10] init=1 <any>: time factor of all integrators in the patch
* state_integrators_cv [OP, IC, HALT] <any>: the state of all integrators in the patch
* reset_integrators_cv [0, 1] init=0 <rising>: resets all the integrators in the patch
* sample_rate_cv [50, 1024] init=255 <any>: set sampling rate of all THAT instances in the patch

type: ondemand
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATIntegrator: </summary>


```
Integrator

inputs:
* X1_cv [-1, 1] init=0 <any>: entry 1 gain 1
* X2_cv [-1, 1] init=0 <any>: entry 2 gain 1
* X3_cv [-1, 1] init=0 <any>: entry 3 gain 10
* X4_cv [-1, 1] init=0 <any>: entry 4 gain 10
* IC_cv [-1, 1] init=0 <any>: initial condition
* time_factor_cv [0.01, 10] init=1: general time factor (dt inertie)
* state_cv [OP, IC, HALT]: switch between IC forced, normal integration, and temp disconnected integration
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation
* reset_cv [0, 1] <rising>: reset the integrator internal value

outputs:
* OUT_cv [-1, 1]: the normalized output
* OVERLOAD_cv [0, 1]: overload output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATInverter: </summary>


```
Inverter

inputs:
* X_cv [-1, 1] init=0 <any>: entry
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation

outputs:
* OUT_cv [-1, 1]: the normalized output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATMultiplier: </summary>


```
Multiplier

inputs:
* X_cv [-1, 1] init=0 <any>: entry 1 gain 1
* Y_cv [-1, 1] init=0 <any>: entry 2 gain 1
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation

outputs:
* OUT_cv [-1, 1]: the normalized output
* OVERLOAD_cv [0, 1]: overload output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>THATSummer: </summary>


```
Summer

inputs:
* X1_cv [-1, 1] init=0 <any>: entry 1 gain 1
* X2_cv [-1, 1] init=0 <any>: entry 2 gain 1
* X3_cv [-1, 1] init=0 <any>: entry 3 gain 1
* X4_cv [-1, 1] init=0 <any>: entry 4 gain 1
* X5_cv [-1, 1] init=0 <any>: entry 5 gain 10
* X6_cv [-1, 1] init=0 <any>: entry 6 gain 10
* X7_cv [-1, 1] init=0 <any>: entry 7 gain 10
* mode_cv [continuous, ondemand]: switch between discrete/continuous computation

outputs:
* OUT_cv [-1, 1]: the normalized output
* OVERLOAD_cv [0, 1]: overload output

type: hybrid
category: THAT
meta: disable default output

```

</details>

<details>
    <summary>Transistor: Minimal nonlinear gain element with internal state (Behavioral, Minimal).</summary>


```
Transistor

Minimal nonlinear gain element with internal state (Behavioral, Minimal).
Designed to be patched freely, including in feedback loops,
and to behave qualitatively like a transistor (gain, saturation,
finite response time).

NOTE: 100% LLM generated (beside the code generation from the docstring)

inputs:
* input_cv [-10, 10] init=0: Input drive signal (base / gate equivalent)
* gain_cv [0.0, 20.0] init=2.0: Small-signal gain (loop gain control)
* sat_cv [0.1, 20.0] init=5.0: Output saturation level (rail / limiting)
* response_cv [0.001, 1.0] init=0.1: Response speed (0 = very slow, 1 = instantaneous)
* reset_cv [0, 1] round <rising>: Reset internal state (output memory)

outputs:
* output_cv [-20, 20]: Output signal (collector / emitter / drain equivalent)

type: hybrid
category: nonlinear

```

</details>

<details>
    <summary>TriggerSchmitt: Simple trigger Schmitt device</summary>


```

Simple trigger Schmitt device

inputs:
# * %inname [%range] %options: %doc
* input_cv [-1.0, 1.0] <any>: input signal
* h_thres_cv [-1.0, 1.0] init=0.2: high threshold
* l_thres_cv [-1.0, 1.0] init=-0.2: low threshold
* type_cv [continuous, ondemand]: type

outputs:
# * %outname [%range]: %doc
* output_cv [0, 1]: output

type: hybrid
category: math
# meta: disable default output

```

</details>

<details>
    <summary>UniversalSlopeGenerator: Serge-inspired Universal Slope Generator (single channel).</summary>


```
UniversalSlopeGenerator

Serge-inspired Universal Slope Generator (single channel).

Generates voltage-controlled slopes for:
- AD / AR envelopes
- Cycling LFOs
- Slew limiting
- Trigger-to-envelope generation
- Free-running function generation

Hybrid operation:
- Reactive when externally triggered
- Continuous when cycle enabled

NOTE: This module is LLM generated and manually fixed (and buggy for some outputs)

inputs:
* trig_cv [0, 1] round <rising>: Rising-edge trigger input. Starts a new slope immediately.
* gate_cv [0, 1] round <rising, falling>: Gate input. Rising edge begins rise phase; falling edge begins fall phase.
* rise_cv [0.001, 10.0] init=0.25: Rise time control. Exponential response.
* fall_cv [0.001, 10.0] init=0.25: Fall time control. Exponential response.
* shape_cv [log, lin, exp]: Curve mode for both rise and fall.
* cycle_cv [off, on] <any>: Cycle enable. When non-zero, slope free-runs continuously,
                       restarting automatically after EOC.
* reset_cv [0, 1] round <rising>: Immediate reset. Forces output to 0 and stops the slope.

outputs:
* out_cv [0, 1]: Main slope output.
* inv_cv [0, 1]: Inverted output (1 - out).
* eor_cv [0, 1]: End Of Rise pulse. Emits a short pulse at the end of the rise phase.
* eoc_cv [0, 1]: End Of Cycle pulse. Emits a short pulse at the end of the fall phase.

type: continuous
category: function-generator
meta: disable default output

```

</details>

