"""Reproduce Cyclopts NamedTuple fields losing Annotated Parameter metadata.

A small image-resizing command stands in for a real application without performing
file I/O. The width field declares help, a parameter group, and a positive-value
validator. The expected behavior is a grouped help entry and rejection of
non-positive widths; the actual behavior can be checked with --help and --width 0.
"""

from typing import Annotated, NamedTuple

from cyclopts import App, Group, Parameter

app = App()
output_group = Group("Output")


def validate_width(type_, value: int) -> None:
    if value <= 0:
        raise ValueError("Width must be greater than zero.")


class ImageOptions(NamedTuple):
    width: Annotated[
        int,
        Parameter(
            group=output_group,
            help="Output width in pixels.",
            validator=validate_width,
        ),
    ] = 1280


def calculate_output_size(
    source_size: tuple[int, int],
    target_width: int,
) -> tuple[int, int]:
    source_width, source_height = source_size
    target_height = round(source_height * target_width / source_width)
    return target_width, target_height


def resize_image(source: str, target_width: int) -> str:
    output_width, output_height = calculate_output_size((1920, 1080), target_width)
    return f"{source}: 1920x1080 -> {output_width}x{output_height}"


@app.default
def cli(
    source: str = "frame.png",
    options: Annotated[ImageOptions, Parameter(name="*")] = ImageOptions(),
) -> None:
    print(resize_image(source, options.width))


if __name__ == "__main__":
    app()
