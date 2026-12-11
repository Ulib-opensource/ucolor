"""Color-space adapters for generic and ICC-profile conversions.

Python has no equivalent of ``java.awt.color.ColorSpace``.  ``ColorSpace`` is
therefore a small D50-PCS protocol users can implement; ``ICCProfile`` is an
optional LittleCMS adapter supplied by the ``icc`` extra.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .color_convert import (
    display_p3_to_xyz,
    gamma_decode,
    gamma_encode,
    linear_display_p3_to_xyz,
    linear_srgb_to_xyz,
    srgb_to_xyz,
    xyz_d50_to_d65,
    xyz_d65_to_d50,
    xyz_d65_to_display_p3,
    xyz_d65_to_linear_display_p3,
    xyz_d65_to_linear_srgb,
    xyz_d65_to_srgb,
)

if TYPE_CHECKING:
    from .ucolor import UColor


class ColorSpace(ABC):
    """Abstract conversion interface whose connection space is CIE XYZ D50."""

    def __init__(self, num_components: int, name: str | None = None) -> None:
        if isinstance(num_components, bool) or not isinstance(num_components, int) or num_components < 1:
            raise ValueError("num_components must be a positive integer")
        self._num_components = num_components
        self.name = name or type(self).__name__

    @property
    def num_components(self) -> int:
        return self._num_components

    @abstractmethod
    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        """Convert native components to the D50 XYZ connection space."""

    @abstractmethod
    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        """Convert D50 XYZ into native component units."""


class SRGBColorSpace(ColorSpace):
    def __init__(self) -> None:
        super().__init__(3, "sRGB")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        x, y, z = srgb_to_xyz(*components)
        return xyz_d65_to_d50(x, y, z)

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return xyz_d65_to_srgb(*xyz_d50_to_d65(*xyz))


class LinearSRGBColorSpace(ColorSpace):
    def __init__(self) -> None:
        super().__init__(3, "linear sRGB")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        for value in components:
            _require_finite(value)
        return xyz_d65_to_d50(*linear_srgb_to_xyz(*components))

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return xyz_d65_to_linear_srgb(*xyz_d50_to_d65(*xyz))


class DisplayP3ColorSpace(ColorSpace):
    def __init__(self) -> None:
        super().__init__(3, "Display-P3")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        return xyz_d65_to_d50(*display_p3_to_xyz(*components))

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return xyz_d65_to_display_p3(*xyz_d50_to_d65(*xyz))


class LinearDisplayP3ColorSpace(ColorSpace):
    def __init__(self) -> None:
        super().__init__(3, "linear Display-P3")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        return xyz_d65_to_d50(*linear_display_p3_to_xyz(*components))

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return xyz_d65_to_linear_display_p3(*xyz_d50_to_d65(*xyz))


class XYZD50ColorSpace(ColorSpace):
    def __init__(self) -> None:
        super().__init__(3, "XYZ D50")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        for value in components:
            _require_finite(value)
        return components  # type: ignore[return-value]

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        return xyz


class ICCProfile(ColorSpace):
    """Optional ICC adapter backed by Pillow's LittleCMS bindings.

    The JDK API uses float precision; Pillow's portable pixel transforms are
    8-bit here.  Install ``ucolor[icc]`` for ICC conversion support.
    """

    def __init__(self, profile: bytes | bytearray | memoryview | str | Path | Any) -> None:
        image_cms = _image_cms()
        if isinstance(profile, (str, Path)):
            raw = Path(profile).read_bytes()
        elif isinstance(profile, (bytes, bytearray, memoryview)):
            raw = bytes(profile)
        else:
            raw = None
        self._ImageCms = image_cms
        self._Image = _image_module()
        self._raw = raw
        self._profile = (
            image_cms.ImageCmsProfile(BytesIO(raw)) if raw is not None else profile
        )
        signature = self._profile_color_space(raw, profile)
        modes = {"RGB ": (3, "RGB"), "CMYK": (4, "CMYK"), "GRAY": (1, "L")}
        if signature not in modes:
            raise ValueError(f"Unsupported ICC device color space: {signature!r}")
        count, pillow_mode = modes[signature]
        self.pillow_mode = pillow_mode
        super().__init__(count, f"ICC {signature.strip()}")
        self._srgb_profile = image_cms.createProfile("sRGB")

    @staticmethod
    def _profile_color_space(raw: bytes | None, profile: Any) -> str:
        if raw is not None and len(raw) >= 20:
            try:
                return raw[16:20].decode("ascii")
            except UnicodeDecodeError:
                pass
        details = getattr(profile, "profile", None)
        signature = getattr(details, "xcolor_space", None)
        if isinstance(signature, bytes):
            signature = signature.decode("ascii", "replace")
        if isinstance(signature, str):
            return signature
        raise ValueError("Cannot determine ICC profile device color space")

    def to_xyz_d50(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        _validate_profile_components(self, components)
        pixels = tuple(_normalized_to_byte(value) for value in components)
        image = self._Image.new(self.pillow_mode, (1, 1), pixels[0] if len(pixels) == 1 else pixels)
        rgb = self._ImageCms.profileToProfile(
            image, self._profile, self._srgb_profile, outputMode="RGB"
        ).getpixel((0, 0))
        d65 = _srgb_bytes_to_xyz(rgb)
        return xyz_d65_to_d50(*d65)

    def from_xyz_d50(self, xyz: tuple[float, float, float]) -> tuple[float, ...]:
        srgb = xyz_d65_to_srgb(*xyz_d50_to_d65(*xyz))
        pixels = tuple(_normalized_to_byte(value) for value in srgb)
        image = self._Image.new("RGB", (1, 1), pixels)
        native = self._ImageCms.profileToProfile(
            image, self._srgb_profile, self._profile, outputMode=self.pillow_mode
        ).getpixel((0, 0))
        if self.num_components == 1:
            native = (native,)
        return tuple(channel / 255.0 for channel in native)

    def to_srgb(self, components: tuple[float, ...]) -> tuple[float, float, float]:
        _validate_profile_components(self, components)
        pixels = tuple(_normalized_to_byte(value) for value in components)
        image = self._Image.new(self.pillow_mode, (1, 1), pixels[0] if len(pixels) == 1 else pixels)
        return tuple(channel / 255.0 for channel in self._ImageCms.profileToProfile(
            image, self._profile, self._srgb_profile, outputMode="RGB"
        ).getpixel((0, 0)))

    def from_srgb(self, components: tuple[float, float, float]) -> tuple[float, ...]:
        pixels = tuple(_normalized_to_byte(value) for value in components)
        image = self._Image.new("RGB", (1, 1), pixels)
        native = self._ImageCms.profileToProfile(
            image, self._srgb_profile, self._profile, outputMode=self.pillow_mode
        ).getpixel((0, 0))
        if self.num_components == 1:
            native = (native,)
        return tuple(channel / 255.0 for channel in native)


def _image_cms() -> Any:
    try:
        from PIL import ImageCms
    except ImportError as exc:
        raise ImportError("ICC profile support requires the optional Pillow dependency; install ucolor[icc]") from exc
    return ImageCms


def _image_module() -> Any:
    try:
        from PIL import Image
    except ImportError as exc:
        raise ImportError("ICC profile support requires the optional Pillow dependency; install ucolor[icc]") from exc
    return Image


def _validate_profile_components(profile: ICCProfile, components: tuple[float, ...]) -> None:
    if len(components) != profile.num_components:
        raise ValueError(f"Expected {profile.num_components} components for {profile.name}")
    for value in components:
        _require_finite(value)


def _normalized_to_byte(value: float) -> int:
    _require_finite(value)
    return max(0, min(255, int(value * 255.0 + 0.5)))


def _srgb_bytes_to_xyz(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    return srgb_to_xyz(*(channel / 255.0 for channel in rgb))


def _require_finite(value: float) -> None:
    from math import isfinite
    if not isfinite(value):
        raise ValueError("Color-space components must be finite")
