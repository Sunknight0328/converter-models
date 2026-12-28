"""Two dimensionless converter examples. No device ratings or hardware parameters."""
import argparse
import csv
from dataclasses import asdict, dataclass
import math
from pathlib import Path


def transfer(phase):
    """Signed single-phase-shift transfer shape, normalized at |phase| = 0.5."""
    if not -.5 <= phase <= .5:
        raise ValueError("Use only the monotone branch")
    return 4 * phase * (1 - abs(phase))


@dataclass
class PI:
    kp: float
    ki: float
    ceiling: float
    integral: float = 0.0

    def step(self, error, dt):
        raw = self.kp * error + self.integral
        limited = min(self.ceiling, max(0.0, raw))
        # Freeze the integral only while the error pushes further into saturation.
        if (raw - limited) * error <= 0:
            self.integral += self.ki * error * dt
        return limited


@dataclass(frozen=True)
class Sample:
    time: float
    voltage: float
    current: float
    reference_current: float
    phase: float
    load: float
    gain: float


def simulate(steps_per_unit=500):
    """Run three consecutive six-unit periods with no controller resets."""
    if not isinstance(steps_per_unit, int) or steps_per_unit < 100:
        raise ValueError("Use at least 100 integration steps per time unit")
    outer = PI(2.2, 1.8, .85)
    inner = PI(.35, 7, .5)
    dt = 1 / steps_per_unit
    voltage = current = 0.0
    samples = []
    for tick in range(18 * steps_per_unit + 1):
        t = tick / steps_per_unit
        load = .30 if t < 6 else .55
        gain = 1.0 if t < 12 else .80
        requested = outer.step(1 - voltage, dt)
        phase = inner.step(requested - current, dt)
        samples.append(Sample(t, voltage, current, requested, phase, load, gain))
        # Two explicit Euler updates from the same state. The lag is illustrative.
        dv = current - load * voltage
        di = (gain * transfer(phase) - current) / .08
        voltage += dt * dv
        current += dt * di
    return samples


def forward(duty, ratio):
    """Ideal equal-magnitude reset, continuous output-inductor current."""
    if not 0 <= duty <= .5 or not math.isfinite(ratio) or ratio <= 0:
        raise ValueError("Need a positive turns ratio and time for symmetric reset")
    reset = duty
    output = duty * ratio
    primary_balance = duty - reset
    inductor_balance = duty * (ratio - output) - (1 - duty) * output
    return {
        "output": output,
        "reset_fraction": reset,
        "idle_fraction": 1 - duty - reset,
        "primary_balance": primary_balance,
        "inductor_balance": inductor_balance,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Write the DAB trace to a new CSV file")
    args = parser.parse_args()
    samples = simulate()
    print("DAB | dimensionless voltage")
    for start, event in [(0, "startup"), (6, "load step"), (12, "gain step")]:
        v = [s.voltage for s in samples if start <= s.time <= start + 6]
        print(f"{event:10} min {min(v):.5f}  max {max(v):.5f}  end {v[-1]:.5f}")
    print("Forward | normalized input = 1, duty = 0.35, ratio = 0.60")
    for key, value in forward(.35, .60).items():
        print(f"{key:18} {value:.5g}")
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(asdict(samples[0])))
            writer.writeheader()
            writer.writerows(asdict(row) for row in samples)


if __name__ == "__main__":
    main()
