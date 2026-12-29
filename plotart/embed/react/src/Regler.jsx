import { useId } from "react";

/** Ein Bedienelement für einen param()-Regler der Skizze. */
export default function Regler({ control: c, value, onChange }) {
  const id = useId();
  let field;
  if (c.kind === "int" || c.kind === "float") {
    field = <input id={id} type="range" min={c.min} max={c.max} step={c.step ?? (c.kind === "int" ? 1 : 0.01)} value={value}
                   onChange={(e) => onChange(Number(e.target.value))} />;
  } else if (c.kind === "choice") {
    field = (
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
        {c.choices.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
      </select>
    );
  } else if (c.kind === "bool") {
    field = <input id={id} type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} />;
  } else {
    field = <input id={id} type={c.kind === "color" ? "color" : "text"} value={value} onChange={(e) => onChange(e.target.value)} />;
  }
  return (
    <div className="regler">
      <label htmlFor={id}>{c.label}</label>
      {field}
      {(c.kind === "int" || c.kind === "float") && <output htmlFor={id}>{c.kind === "int" ? value : Number(value).toFixed(2)}</output>}
    </div>
  );
}
