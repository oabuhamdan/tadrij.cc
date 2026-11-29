/** A percent that counts up once on load (design note `n_motion`); screen readers read the final value only. */
import { useCountUp } from "../../design-system/useCountUp";

export function CountUpPercent({ value }: { value: number }) {
  const shown = useCountUp(value);
  return (
    <>
      <span aria-hidden="true">{`${shown}%`}</span>
      <span className="visually-hidden">{`${value}%`}</span>
    </>
  );
}
