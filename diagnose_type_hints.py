"""Inspect how get_type_hints handles Annotated fields in both parameter groups.

Both parameter-group types should lose Parameter metadata with the default
include_extras=False and retain it with include_extras=True. This isolates Python's
type-hint behavior from Cyclopts's different field-discovery code paths.
"""

from typing import get_type_hints

from cyclopts import Parameter
from control_dataclass import ImageOptions as DataclassOptions
from repro import ImageOptions as NamedTupleOptions


def report_type_hints(options_type: type) -> None:
    for include_extras in (False, True):
        width_hint = get_type_hints(options_type, include_extras=include_extras)["width"]
        metadata = getattr(width_hint, "__metadata__", ())
        parameter_count = sum(isinstance(item, Parameter) for item in metadata)
        print(f"{options_type.__name__} ({options_type.__module__})")
        print(f"  include_extras={include_extras}")
        print(f"  width hint: {width_hint!r}")
        print(f"  Parameter metadata count: {parameter_count}")


if __name__ == "__main__":
    report_type_hints(NamedTupleOptions)
    report_type_hints(DataclassOptions)
