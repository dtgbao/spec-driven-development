import { useEffect, useState } from "react";
import { clinicTime } from "./time";

export function Slots() {
  const [slots, setSlots] = useState<string[]>([]);
  useEffect(() => {
    fetch("/slots/").then((r) => r.json()).then((d) => setSlots(d.slots));
  }, []);
  return <ul>{slots.map((s) => <li key={s}>{clinicTime(s)}</li>)}</ul>;
}
