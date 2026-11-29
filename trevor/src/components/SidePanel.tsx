import { useMemo } from "react";
import type {
	Connection,
	MidiDevice,
	MidiDeviceWithSection,
	VirtualDevice,
	VirtualDeviceWithSection,
} from "../model";
import { useTrevorDispatch, useTrevorSelector } from "../store";
import {
	setBarSelection,
	setOldView,
	setRackZoom,
} from "../store/runtimeSlice";
import { generateAcronym } from "../utils/utils";
import { useTrevorWebSocket } from "../websockets/websocket";
import { ConnectionList } from "./ConnectionList";
import { DeviceInfoPanel } from "./DeviceInfoPanel";
import { Button } from "./widgets/BaseComponents";

const ORIENTATIONS = {
	horizontal: "⇅",
	vertical: "⇄",
};

interface SidePanelProps {
	isExpanded: boolean;
	onToggleExpand: () => void;
	currentSelected: string | undefined;
	onDeviceSelect: (device: MidiDevice | VirtualDevice) => void;
	displayedSection:
		| MidiDeviceWithSection
		| VirtualDeviceWithSection
		| undefined;
	onSectionChange: (
		section: MidiDeviceWithSection | VirtualDeviceWithSection | undefined,
	) => void;
	selectedConnection: string | undefined;
	orientation: "horizontal" | "vertical";
	onToggleOrientation: () => void;
	isMemoryOpen: boolean;
	onOpenMemory: () => void;
	onSavePatch: () => void;
	onOpenPlayground: () => void;
	onResetAll: () => void;
	onOpenAbout: () => void;
	onDeleteAllConnections: () => void;
	onConnectionClick: (connection: Connection) => void;
	onDeselect: () => void;
	onMidiDeviceClick: (device: MidiDevice) => void;
}

export const SidePanel = ({
	isExpanded,
	onToggleExpand,
	currentSelected,
	onDeviceSelect,
	displayedSection,
	onSectionChange,
	selectedConnection,
	orientation,
	onToggleOrientation,
	isMemoryOpen,
	onOpenMemory,
	onSavePatch,
	onOpenPlayground,
	onResetAll,
	onOpenAbout,
	onDeleteAllConnections,
	onConnectionClick,
	onDeselect,
	onMidiDeviceClick,
}: SidePanelProps) => {
	const trevorSocket = useTrevorWebSocket();
	const dispatch = useTrevorDispatch();
	const oldView = useTrevorSelector((state) => state.runTime.oldView);
	const toggleOldView = () => dispatch(setOldView(!oldView));
	const rackZoom = useTrevorSelector((state) => state.runTime.rackZoom);
	const toggleRackZoom = (level: 1 | 2) =>
		dispatch(setRackZoom(rackZoom === level ? 0 : level));
	const midi_devices = useTrevorSelector((state) => state.nallely.midi_devices);
	const virtual_devices = useTrevorSelector(
		(state) => state.nallely.virtual_devices,
	);
	const currentAddress = useTrevorSelector(
		(state) => state.runTime.currentAddress,
	);

	const barSelection = useTrevorSelector((state) => state.runTime.barSelection);
	const associateMode = useTrevorSelector(
		(state) => state.runTime.associateMode,
	);
	const selectedLines = useMemo(() => {
    if (!associateMode || barSelection === null) {
      return null;
    }
		const [deviceId, sectionName, portName] = barSelection.split("::");
		const virtual = virtual_devices.find((d) => d.id === Number(deviceId));
		const midi = midi_devices.find((d) => d.id === Number(deviceId));
		const short = (name: string) => generateAcronym(name, 7, true);
		if (virtual) {
			const port = virtual.meta.parameters.find((p) => p.cv_name === portName);
			return [short(virtual.repr), short(port?.name ?? portName)];
		}
		if (midi) {
			const section = midi.meta.sections.find(
				(s) =>
					s.name === sectionName ||
					s.pads_or_keys?.section_name === sectionName,
			);
			const port = [
				...(section?.parameters ?? []),
				...(section?.pitchwheels ?? []),
			].find((p) => p.name === portName);
			return [
				short(midi.repr),
				short(sectionName),
				short(port?.name ?? section?.pads_or_keys?.name ?? portName),
			];
		}
		return null;
	}, [associateMode, barSelection, virtual_devices, midi_devices]);

	const all_devices = useMemo(
		() => [...midi_devices, ...virtual_devices],
		[midi_devices, virtual_devices],
	);

	return (
		<div
			style={{
				position: "relative",
				width: "40px",
				minWidth: "40px",
				flexShrink: 0,
			}}
		>
			<div
				style={{
					display: "flex",
					flexDirection: "column",
					gap: "2px",
					paddingLeft: "2px",
					...(isExpanded
						? {
								position: "absolute",
								top: 0,
								right: 0,
								width: "262px",
								overflowY: "auto",
								height: "100%",
								backgroundColor: "rgb(192, 192, 192)",
								zIndex: 35,
							}
						: {
								minWidth: "40px",
							}),
				}}
			>
				<Button
					text={isExpanded ? "»" : "«"}
					tooltip={isExpanded ? "Open panel" : "Close panel"}
					onClick={onToggleExpand}
					activated={isExpanded}
					style={{
						width: "inherit",
						textAlign: "left",
						paddingLeft: "4px",
						height: "20px",
					}}
				/>
				{isExpanded ? (
					<div className="device-patching-side-section">
						<div
							style={{
								display: "flex",
								gap: "4px",
								alignItems: "center",
								padding: "4px",
							}}
						>
							<Button
								text={"⟳"}
								tooltip="Pull full state"
								variant={"big"}
								style={{ backgroundColor: "var(--button-bg-color)" }}
								onClick={() => trevorSocket?.pullFullState()}
							/>
							<select
								style={{ width: "100%" }}
								value={currentSelected ?? ""}
								title="Select device to setup"
								onChange={(e) => {
									const val = e.target.value;
									const device = all_devices.find(
										(d) => `${d.id}::${d.repr}` === val,
									);
									if (!device) return;
									onDeviceSelect(device);
								}}
							>
								<option value={""} dir="ltr">
									--
								</option>
								{all_devices.map((device) => (
									<option
										key={device.repr}
										value={`${device.id}::${device.repr}`}
										dir="ltr"
									>
										{device.repr}
									</option>
								))}
							</select>
						</div>
						<div>
							<div className="device-patching-middle-panel">
								<div className="information-panel">
									<DeviceInfoPanel
										currentSelected={currentSelected}
										displayedSection={displayedSection}
										onDeselect={onDeselect}
										onMidiDeviceClick={onMidiDeviceClick}
										onSectionChange={onSectionChange}
									/>
								</div>
							</div>
							<div className="bottom-right-panel">
								<ConnectionList
									selectedConnection={selectedConnection}
									onConnectionClick={onConnectionClick}
									onDeleteAllConnections={onDeleteAllConnections}
								/>
							</div>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Addresses"
								tooltip="Opens the memory manager"
								onClick={onOpenMemory}
								activated={isMemoryOpen}
								className="menu-button"
							/>
							<Button
								text={`Save at 0x${currentAddress?.hex ?? "????"}`}
								tooltip={`Save the session at address  0x${currentAddress?.hex ?? "????"}`}
								onClick={onSavePatch}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Rack view"
								tooltip="Shows racks instead of inlined devices"
								onClick={toggleOldView}
								activated={oldView}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Zoom racks"
								tooltip="Zooms the racks: a rack row fills the screen across (two rack rows in horizontal mode)"
								onClick={() => toggleRackZoom(1)}
								activated={rackZoom === 1}
								disabled={oldView}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Zoom parameters"
								tooltip="Zooms the racks: a parameter fills the screen across (one rack row in horizontal mode)"
								onClick={() => toggleRackZoom(2)}
								activated={rackZoom === 2}
								disabled={oldView}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Open playground"
								tooltip="Opens the playground"
								onClick={onOpenPlayground}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="Reset all"
								tooltip="Reset the session"
								onClick={onResetAll}
								className="menu-button"
							/>
						</div>
						<div className="device-patching-top-panel">
							<Button
								text="About"
								tooltip="Opens the about menu"
								onClick={onOpenAbout}
								className="menu-button"
							/>
						</div>
					</div>
				) : (
					<div style={{ display: "flex", flexDirection: "column", gap: "2px" }}>
						<Button
							text={ORIENTATIONS[orientation]}
							tooltip="Change orientation"
							onClick={onToggleOrientation}
							style={{
								width: "inherit",
								height: "37px",
							}}
						/>
						<Button
							text="save"
							tooltip="Save patch"
							onClick={onSavePatch}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "11px",
							}}
						/>
						<Button
							text="zoom"
							tooltip="Zooms the racks: a rack row fills the screen across (two rack rows in horizontal mode)"
							onClick={() => toggleRackZoom(1)}
							activated={rackZoom === 1}
							disabled={oldView}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "11px",
							}}
						/>
						<Button
							text="zoom+"
							tooltip="Zooms the racks: a parameter fills the screen across (one rack row in horizontal mode)"
							onClick={() => toggleRackZoom(2)}
							activated={rackZoom === 2}
							disabled={oldView}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "11px",
							}}
						/>
						{/*<Button
							text="rack"
							tooltip="Shows rack instead of inlined devices"
							onClick={toggleOldView}
							activated={oldView}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "11px",
							}}
						/>*/}
						<Button
							text={`0x${currentAddress?.hex ?? "????"}`}
							tooltip="Manage memory"
							onClick={onOpenMemory}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "11px",
							}}
						/>
						<Button
							text={"⟳"}
							tooltip="Pull full state"
							variant={"big"}
							style={{
								width: "inherit",
								height: "37px",
								fontSize: "18px",
								backgroundColor: "var(--button-bg-color)",
							}}
							onClick={() => trevorSocket?.pullFullState()}
						/>
						{selectedLines && (
							<Button
								text={selectedLines.join("\n")}
								tooltip="Selected port: click to deselect it"
								onClick={() => dispatch(setBarSelection(null))}
								activated
								style={{
									width: "inherit",
									// the height of three lines (MIDI device), whatever the number of lines shown
									height: 40,
									boxSizing: "border-box",
									display: "flex",
									alignItems: "center",
									justifyContent: "center",
									padding: 0,
									fontSize: "9px",
									lineHeight: 1.2,
									whiteSpace: "pre", // one name per line
									overflow: "hidden",
								}}
							/>
						)}
					</div>
				)}
			</div>
		</div>
	);
};
