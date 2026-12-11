# UColor for C++

The C++17 interface to UColor lives in `include/ucolor/ucolor.hpp` and uses the `ucolor` namespace. It provides immutable `ucolor::UColor` values, standard C++ arrays/vectors, exceptions for invalid operations, C++ color-space callbacks, ANSI styling and terminal text helpers.

The static archive built here bundles the shared C11 color engine with the C++ API; consumers only need to build and link the C++ subproject.

## Build and test

From this directory:

```bash
make
make test
```

This builds `build/libucolor_cpp.a`, runs the C++ API tests, then runs the shared engine's 148-case Java parity harness from `c/`. The build uses a C11 compiler for the shared engine and a C++17 compiler for the public interface. The strict warning set is enabled by default. Run `make clean` to remove the C++ build artifacts; `make -C ../c clean` also removes the C parity binary.

To link an application manually:

```bash
g++ -std=c++17 -Iinclude -I../c/include app.cpp build/libucolor_cpp.a -lm -o app
```

## Quick start

```cpp
#include <iostream>
#include "ucolor/ucolor.hpp"

int main() {
    using ucolor::UColor;

    const auto coral = UColor::css("coral");
    std::cout << coral.toHex() << '\n';
    coral.bold().printlnTo(std::cout, "Hello from UColor");

    const auto translucent = UColor::rgba(255, 0, 0, 128);
    translucent.on(UColor::rgb(255, 255, 255))
        .printlnTo(std::cout, "Composited over white");
}
```

## API notes

`UColor` stores the shared engine's XYZ D65 coordinates and normalized double-precision alpha. Integer RGB/RGBA and hex results are clipped 8-bit sRGB views; profile getters preserve extended-range channels. Factories cover RGB/RGBA, hex, CSS Color 4, HSL/HWB, Lab/LCH, OKLab/OKLCH, XYZ, Display-P3, A98-RGB, Rec. 2020, ProPhoto RGB and CMYK.

Color conversion, mixing, compositing, WCAG contrast, gradients and rainbow palettes are available as value-returning methods. `ColorSpace` accepts `std::function` callbacks to and from XYZ D50; built-in adapters are provided for sRGB, linear sRGB, Display-P3, linear Display-P3, A98-RGB, Rec. 2020, ProPhoto RGB and XYZ D50. The `fromICCProfile` / `toICCProfile` names adapt these callbacks only: unlike Java's ICC integration, the C++/C core does not include a color-management module or read ICC profile bytes.

Invalid arguments map to standard exceptions: invalid arguments to `std::invalid_argument`, out-of-range values to `std::out_of_range`, invalid terminal state to `std::logic_error`, and profile/conversion failures to `std::runtime_error`. Terminal mode and palette configuration are process-global, matching the C API.

Terminal text helpers handle ANSI stripping, terminal-cell width, visible escaping and OSC 8 links. Stream output is explicit through `printTo` and `printlnTo`; the library does not write to `std::cout` unless the caller passes it.
