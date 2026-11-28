
"""Cost ledger: the single source of truth."""
import csv
import time
from contextlib import contextmanager
from . import config

FIELDS = [
    "run_id", "config", "conv_id", "turn_id", "stage", "backend",
    "model", "in_tokens", "out_tokens", "seconds", "cost_usd",
    "cost_method", "cache_hit", "note"
]


class Ledger:
    def __init__(self, run_id, cfg_name, max_hosted_calls=None):
        self.run_id, self.cfg_name = run_id, cfg_name
        self.rows = []
        self.ctx = {"conv_id": "", "turn_id": 0}
        self.max_hosted_calls = max_hosted_calls
        self.hosted_calls = 0

    def set_ctx(self, conv_id, turn_id):
        self.ctx = {"conv_id": conv_id, "turn_id": turn_id}

    @staticmethod
    def local_cost(seconds, watts_key="gpu_watts"):
        """Electricity + hardware amortization for local stages."""
        a = config.load("assumptions")
        watts = config.require(a[watts_key], f"assumptions.yaml:{watts_key}")
        kwh = config.require(a["kwh_price_usd"], "assumptions.yaml:kwh_price_usd")
        hw = config.require(a["hw_price_usd"], "assumptions.yaml:hw_price_usd")
        life = config.require(a["hw_life_hours"], "assumptions.yaml:hw_life_hours")
        util = config.require(a["utilization"], "assumptions.yaml:utilization")

        return (
            watts * seconds / 3.6e6 * kwh
            + hw / (life * 3600 * util) * seconds
        )

    @staticmethod
    def hosted_cost(model, in_tok, out_tok):
        """Calculate hosted API cost using official token prices."""
        p = config.load("pricing")["hosted"].get(model)

        if p is None:
            raise RuntimeError(f"No price for {model} in pricing.yaml")

        pin = config.require(p["in"], f"pricing.yaml:{model}.in")
        pout = config.require(p["out"], f"pricing.yaml:{model}.out")

        return (in_tok * pin + out_tok * pout) / 1e6

    def check_cap(self):
        """Prevent uncontrolled hosted API calls."""
        if (
            self.max_hosted_calls is not None
            and self.hosted_calls >= self.max_hosted_calls
        ):
            raise RuntimeError(
                f"Hosted call cap reached ({self.max_hosted_calls})."
            )

        self.hosted_calls += 1

    def log(
        self, stage, backend, model="", in_tok=0, out_tok=0,
        seconds=0.0, cache_hit=False, note="", watts_key="gpu_watts"
    ):
        if backend == "bedrock":
            cost = self.hosted_cost(model, in_tok, out_tok)
            method = "list_price"
        else:
            cost = self.local_cost(seconds, watts_key)
            method = "local_amortized"

        self.rows.append(
            dict(
                run_id=self.run_id,
                config=self.cfg_name,
                **self.ctx,
                stage=stage,
                backend=backend,
                model=model,
                in_tokens=in_tok,
                out_tokens=out_tok,
                seconds=round(seconds, 5),
                cost_usd=cost,
                cost_method=method,
                cache_hit=cache_hit,
                note=note,
            )
        )

    @contextmanager
    def timed(self, stage, backend="local", model="", watts_key="gpu_watts", **kw):
        """Time a block and automatically add its cost to the ledger."""
        start = time.perf_counter()
        box = {}
        yield box

        self.log(
            stage,
            backend,
            model,
            seconds=time.perf_counter() - start,
            watts_key=watts_key,
            **{**kw, **box},
        )

    def total(self, since=0):
        return sum(row["cost_usd"] for row in self.rows[since:])

    def save(self, path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
