<?php

declare(strict_types=1);

namespace UColor;

enum ColorMode: string
{
    case AUTO = 'auto';
    case TRUE_COLOR = 'true_color';
    case COLORS_256 = 'colors_256';
    case COLORS_16 = 'colors_16';
    case NONE = 'none';
}
