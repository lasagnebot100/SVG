import type { ForwardRefExoticComponent, IframeHTMLAttributes, RefAttributes } from "react";

export type PlotartValue = number | string | boolean;
export type PlotartParams = Record<string, PlotartValue>;

/** Ein Regler der Skizze, wie ihn param() anlegt. */
export interface PlotartControl {
  name: string;
  label: string;
  kind: "int" | "float" | "choice" | "bool" | "color" | "str";
  default: PlotartValue;
  min?: number | null;
  max?: number | null;
  step?: number | null;
  /** [Wert, Beschriftung] bei kind "choice" */
  choices?: [string, string][] | null;
}

export interface PlotartState {
  seed: number;
  params: PlotartParams;
}

export interface PlotartInfo extends PlotartState {
  title: string;
  width: number;
  height: number;
  animated: boolean;
  interactive: boolean;
  controls: PlotartControl[];
}

export interface PlotartWerkHandle {
  random(): void;
  reset(): void;
  play(): void;
  pause(): void;
  /** Aktuelles Bild als PNG (Data-URL) oder null, wenn noch nichts gezeichnet ist. */
  toImage(): Promise<string | null>;
}

export interface PlotartWerkProps
  extends Omit<IframeHTMLAttributes<HTMLIFrameElement>, "src" | "onChange" | "onError" | "sandbox" | "srcDoc"> {
  /** Adresse der Seite werk.html */
  src: string;
  title?: string;
  seed?: number;
  params?: PlotartParams;
  /** Seitenverhältnis als CSS-Wert, z. B. "4 / 3" */
  ratio?: string;
  controls?: boolean;
  start?: "auto" | "click";
  /** Einmal, sobald das erste Bild da ist: Größe, Seed und alle Regler */
  onReady?(info: PlotartInfo): void;
  /** Nach jeder weiteren Änderung von Seed oder Reglern */
  onChange?(state: PlotartState): void;
  onError?(error: Error): void;
}

declare const PlotartWerk: ForwardRefExoticComponent<PlotartWerkProps & RefAttributes<PlotartWerkHandle>>;
export default PlotartWerk;
