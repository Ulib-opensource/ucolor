# UColor

Bibliothèque Java pour afficher du texte coloré en terminal. Zero dépendance.

## Espaces colorimétriques

| Espace | Exemple |
|--------|---------|
| RGB | `UColor.rgb(255, 100, 50)` |
| Hexadécimal | `UColor.hex("#FF6432")` |
| HSL | `UColor.hsl(200, 80, 50)` |
| OKLCH | `UColor.oklch(0.7, 0.15, 150)` |
| CSS (148 couleurs) | `UColor.css("coral")` |

## Utilisation

```java
import ucolor.UColor;

// Couleurs de base
UColor.css("coral").println("Hello world!");
UColor.hex("#00BFFF").bold().println("Deep Sky Blue en gras");
UColor.hsl(280, 70, 60).italic().println("Violet en italique");

// Printf
UColor.rgb(0, 200, 100).printf("Progression: %d%%%n", 87);

// Foreground + Background
UColor.css("white").on(UColor.css("darkred")).println(" ERREUR CRITIQUE ");

// Gradient OKLCH
for (int h = 0; h < 360; h += 10) {
    UColor.oklch(0.7, 0.15, h).print("\u2588");
}
System.out.println();

// Conversions
UColor c = UColor.hex("#FF6432");
System.out.println("RGB:   " + java.util.Arrays.toString(c.toRgb()));
System.out.println("HSL:   " + java.util.Arrays.toString(c.toHsl()));
System.out.println("OKLCH: " + java.util.Arrays.toString(c.toOklch()));
System.out.println("Hex:   " + c.toHex());
```

## Styles

```java
UColor.css("red").bold().println("Gras");
UColor.css("blue").italic().println("Italique");
UColor.css("green").underline().println("Souligné");
UColor.css("yellow").strikethrough().println("Barré");
UColor.css("coral").bold().underline().println("Chaînable");
```

| Style | Méthode |
|-------|---------|
| Gras | `.bold()` |
| Faible | `.dim()` |
| Italique | `.italic()` |
| Souligné | `.underline()` |
| Clignotant | `.blink()` |
| Inversé | `.reverse()` |
| Barré | `.strikethrough()` |

## API

### Création

```java
UColor.rgb(r, g, b)          // RGB [0-255]
UColor.hex("#RRGGBB")        // Hex (aussi #RGB, RRGGBB, RGB)
UColor.hsl(h, s, l)          // HSL (h: 0-360, s: 0-100, l: 0-100)
UColor.oklch(L, C, h)        // OKLCH (L: 0-1, C: 0-0.4, h: 0-360)
UColor.css("name")           // 148 couleurs CSS nommées
```

### Sortie

```java
color.print("texte");              // sans saut de ligne
color.println("texte");            // avec saut de ligne
color.printf("x=%d", 42);         // formaté
color.printTo(System.err, "err");  // vers un flux

color.wrap("texte");               // String avec couleur fg
color.wrapBg("texte");             // String avec couleur bg
color.fg();                        // séquence ANSI foreground
color.bg();                        // séquence ANSI background
UColor.reset();                    // "\033[0m"
UColor.strip(ansiString);          // retire les séquences ANSI
```

### Conversions

```java
color.toRgb();    // int[3]
color.toHex();    // "#RRGGBB"
color.toHsl();    // double[3]
color.toOklch();  // double[3]
```

### Détection terminal

```java
UColor.isSupported()           // support couleurs
UColor.is24BitSupported()      // support truecolor
UColor.forceMode(ColorMode.NONE)        // désactiver
UColor.forceMode(ColorMode.TRUE_COLOR)  // forcer 24-bit
UColor.forceMode(ColorMode.AUTO)        // auto-détection
```

## Build

```bash
./gradlew build    # compiler
./gradlew test     # lancer les 74 tests
./gradlew jar      # générer build/libs/ucolor-1.0.0.jar
```

## Qualité

- **74 tests** JUnit 5
- **Zero dépendance** runtime
- **Immutable** et thread-safe
- **Java 11+**

## License

MIT
