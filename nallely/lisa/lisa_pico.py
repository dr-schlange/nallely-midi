"""
Generated configuration for the dr-schlange - LISA
"""

import nallely


class GeneralSection(nallely.Module):
    gain = nallely.ModuleParameter(3, init_value=127, description="General Gain")
    master_volume = nallely.ModuleParameter(
        7, init_value=127, description="General Volume"
    )
    panning = nallely.ModuleParameter(14, init_value=64, description="Panning")
    spread = nallely.ModuleParameter(13, description="Stereo spread of the voices")
    spread_mode = nallely.ModuleParameter(
        19,
        description="How a note gets its stereo position",
        accepted_values=["voice_index", "note", "random", "ping_pong"],
    )
    engine_select = nallely.ModuleParameter(8, description="Engine Selection")
    voice_mode = nallely.ModuleParameter(
        2, description="Mode for the voices", accepted_values=["poly", "unison", "mono"]
    )
    detune = nallely.ModuleParameter(
        4, init_value=70, description="Detune applied to secondary voice in unison mode"
    )
    sustain = nallely.ModuleParameter(
        64, description="Sustain (Hold notes)", accepted_values=["OFF", "ON"]
    )
    midi_dev = nallely.ModuleParameter(127, description="Dev functions")


class ButtonsSection(nallely.Module):
    b1 = nallely.ModuleParameter(100, description="B1")
    b2 = nallely.ModuleParameter(101, description="B2")
    b3 = nallely.ModuleParameter(102, description="B3")
    b4 = nallely.ModuleParameter(103, description="B4")
    b5 = nallely.ModuleParameter(104, description="B5")
    b6 = nallely.ModuleParameter(21, description="B6")
    b7 = nallely.ModuleParameter(22, description="B7")
    b8 = nallely.ModuleParameter(23, description="B8")
    pot_switch = nallely.ModuleParameter(
        20, description="Pot switch state (127 on, 0 off)"
    )


class EnvelopeSection(nallely.Module):
    attack = nallely.ModuleParameter(11, description="Envelope Attack")
    release = nallely.ModuleParameter(12, description="Envelope Release")


class FilterSection(nallely.Module):
    type = nallely.ModuleParameter(
        75,
        description="Filter Type",
        accepted_values=["lowpass", "highpass", "bandpass"],
    )
    cutoff = nallely.ModuleParameter(74, description="Filter Cutoff")
    resonance = nallely.ModuleParameter(71, description="Filter Resonance")
    env_amount = nallely.ModuleParameter(
        76,
        init_value=64,
        description="Filter envelope amount: each note envelope opens the filter above the cutoff",
    )


class RingmodSection(nallely.Module):
    carrier = nallely.ModulePitchwheel(channel=13, stream=True)
    ratio = nallely.ModuleParameter(
        24,
        init_value=16,
        description="Ring mod carrier speed, as a ratio of the note's pitch",
    )
    amount = nallely.ModuleParameter(25, description="Ring mod dry/wet")
    sync = nallely.ModuleParameter(
        26, description="Ring mod hard sync", accepted_values=["OFF", "ON"]
    )


class ModulationSection(nallely.Module):
    timbre = nallely.ModuleParameter(9, description="Timbre")
    timbre_mod = nallely.ModuleParameter(16, description="Timbre Modulation")
    color = nallely.ModuleParameter(10, description="Color")
    color_mod = nallely.ModuleParameter(17, description="Color Modulation")
    FM_mod = nallely.ModuleParameter(15, description="FM Modulation")
    FM_slew = nallely.ModuleParameter(
        18, description="Slew applied to the FM modulation"
    )


class WavetableSection(nallely.Module):
    stream_table1 = nallely.ModulePitchwheel(channel=0, stream=True)
    stream_table2 = nallely.ModulePitchwheel(channel=1, stream=True)
    stream_table3 = nallely.ModulePitchwheel(channel=2, stream=True)
    stream_table4 = nallely.ModulePitchwheel(channel=3, stream=True)
    phase_ratio_table1 = nallely.ModulePitchwheel(channel=5, stream=True)
    phase_ratio_table2 = nallely.ModulePitchwheel(channel=6, stream=True)
    phase_ratio_table3 = nallely.ModulePitchwheel(channel=7, stream=True)
    phase_ratio_table4 = nallely.ModulePitchwheel(channel=8, stream=True)
    phase_offset_table1 = nallely.ModulePitchwheel(channel=9, stream=True)
    phase_offset_table2 = nallely.ModulePitchwheel(channel=10, stream=True)
    phase_offset_table3 = nallely.ModulePitchwheel(channel=11, stream=True)
    phase_offset_table4 = nallely.ModulePitchwheel(channel=12, stream=True)
    level_table1 = nallely.ModuleParameter(
        96, init_value=127, description="Wavetable 1 mix level"
    )
    level_table2 = nallely.ModuleParameter(
        97, init_value=127, description="Wavetable 2 mix level"
    )
    level_table3 = nallely.ModuleParameter(
        98, init_value=127, description="Wavetable 3 mix level"
    )
    level_table4 = nallely.ModuleParameter(
        99, init_value=127, description="Wavetable 4 mix level"
    )
    hard_sync = nallely.ModuleParameter(
        91, description="Hard sync all wavetable phases", accepted_values=["OFF", "ON"]
    )
    phase_reset = nallely.ModuleParameter(126, description="Reset the phase")
    phase_offset = nallely.ModuleParameter(
        125, description="Add an offset to the phase"
    )
    retrigger = nallely.ModuleParameter(
        124, description="Reset the phase on note strike", accepted_values=["OFF", "ON"]
    )
    freeze_all = nallely.ModuleParameter(
        123,
        description="Freeze all the current wavetables",
        accepted_values=["OFF", "ON"],
    )
    freeze_wt1 = nallely.ModuleParameter(
        119, description="Freezes wavetable 1", accepted_values=["OFF", "ON"]
    )
    freeze_wt2 = nallely.ModuleParameter(
        120, description="Freezes wavetable 2", accepted_values=["OFF", "ON"]
    )
    freeze_wt3 = nallely.ModuleParameter(
        121, description="Freezes wavetable 3", accepted_values=["OFF", "ON"]
    )
    freeze_wt4 = nallely.ModuleParameter(
        122, description="Freezes wavetable 4", accepted_values=["OFF", "ON"]
    )
    reset_all_write_idx = nallely.ModuleParameter(
        118, description="Reset all write indices", accepted_values=["OFF", "ON"]
    )
    reset_all_wt = nallely.ModuleParameter(
        117, description="Reset all wavetables", accepted_values=["OFF", "ON"]
    )
    mode_wt1 = nallely.ModuleParameter(
        112,
        description="Filter Type",
        accepted_values=["circular", "scroll", "manual", "manual_interpolated"],
    )
    mode_wt2 = nallely.ModuleParameter(
        113,
        description="Filter Type",
        accepted_values=["circular", "scroll", "manual", "manual_interpolated"],
    )
    mode_wt3 = nallely.ModuleParameter(
        114,
        description="Filter Type",
        accepted_values=["circular", "scroll", "manual", "manual_interpolated"],
    )
    mode_wt4 = nallely.ModuleParameter(
        115,
        description="Filter Type",
        accepted_values=["circular", "scroll", "manual", "manual_interpolated"],
    )
    index_wt1 = nallely.ModuleParameter(108, description="Wavetable 1 write index")
    index_wt2 = nallely.ModuleParameter(109, description="Wavetable 2 write index")
    index_wt3 = nallely.ModuleParameter(110, description="Wavetable 3 write index")
    index_wt4 = nallely.ModuleParameter(111, description="Wavetable 4 write index")
    sluggish_mode = nallely.ModuleParameter(
        94,
        description="Activates the sluggish-memory mode",
        accepted_values=["ON", "OFF"],
    )
    slug_depth = nallely.ModuleParameter(
        93, init_value=64, description="Slug mode depth (buffer size)"
    )
    manual_slug_level = nallely.ModuleParameter(
        107, description="All wavetables slug blend level controled from external CC"
    )
    auto_slug_factor = nallely.ModuleParameter(
        105,
        description="Activates the auto-slug factor for the sluggish mode",
        accepted_values=["ON", "OFF"],
    )
    sluggish_factor = nallely.ModuleParameter(
        106, init_value=20, description="How sluggish is speed between blends"
    )
    auto_slug_direction = nallely.ModuleParameter(
        92,
        description="Do we blend with the near past or distant past (default near past)",
        accepted_values=["forward", "backward"],
    )


class FeaturesSection(nallely.Module):
    peak_envelope = nallely.ModuleParameter(
        95, description="Computed peak envelope (disabled atm)"
    )


class KeysSection(nallely.Module):
    notes = nallely.ModulePadsOrKeys()
    pitchwheel = nallely.ModulePitchwheel(channel=4, stream=True)


class Lisa(nallely.MidiDevice):
    general: GeneralSection
    buttons: ButtonsSection
    envelope: EnvelopeSection
    filter: FilterSection
    ringmod: RingmodSection
    modulation: ModulationSection
    wavetable: WavetableSection
    features: FeaturesSection
    keys: KeysSection

    def __init__(self, device_name=None, *args, **kwargs):
        super().__init__(
            *args,
            device_name=device_name or "LISA",
            **kwargs,
        )

    @property
    def general(self) -> GeneralSection:
        return self.modules.general

    @property
    def buttons(self) -> ButtonsSection:
        return self.modules.buttons

    @property
    def envelope(self) -> EnvelopeSection:
        return self.modules.envelope

    @property
    def filter(self) -> FilterSection:
        return self.modules.filter

    @property
    def ringmod(self) -> RingmodSection:
        return self.modules.ringmod

    @property
    def modulation(self) -> ModulationSection:
        return self.modules.modulation

    @property
    def wavetable(self) -> WavetableSection:
        return self.modules.wavetable

    @property
    def features(self) -> FeaturesSection:
        return self.modules.features

    @property
    def keys(self) -> KeysSection:
        return self.modules.keys
