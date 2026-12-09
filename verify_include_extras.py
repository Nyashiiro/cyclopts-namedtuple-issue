"""Test include_extras=True as a candidate fix for NamedTuple field discovery.

This monkey-patches only Cyclopts's NamedTuple field parser in the current process;
it does not modify the installed package. The command is imported unchanged from
repro.py so that help, grouping, validation, and the field default can be checked again.
"""

from typing import get_type_hints

import cyclopts.field_info as field_info_module
from cyclopts.field_info import FieldInfo


def namedtuple_field_infos_with_extras(hint) -> dict[str, FieldInfo]:
    out = {}
    type_hints = get_type_hints(hint, include_extras=True)
    for name in hint._fields:
        out[name] = FieldInfo(
            names=(name,),
            kind=FieldInfo.POSITIONAL_OR_KEYWORD,
            annotation=type_hints.get(name, str),
            default=hint._field_defaults.get(name, FieldInfo.empty),
            required=name not in hint._field_defaults,
        )
    return out


field_info_module._namedtuple_field_infos = namedtuple_field_infos_with_extras

from repro import app


if __name__ == "__main__":
    app()
