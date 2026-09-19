# Tiny 3-wide x 6-tall bitmap digits, sized to fit four of them plus a colon
# across the Pico Unicorn Pack's 16x7 LED matrix (row 6 is left spare).

FONT = {
    "0": ("111", "101", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "100", "111"),
    "3": ("111", "001", "111", "001", "001", "111"),
    "4": ("101", "101", "111", "001", "001", "001"),
    "5": ("111", "100", "111", "001", "001", "111"),
    "6": ("111", "100", "111", "101", "101", "111"),
    "7": ("111", "001", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "101", "111"),
    "9": ("111", "101", "111", "001", "001", "111"),
}


def draw_digit(pu, x0, y0, digit, rgb):
    rows = FONT[str(digit)]
    for row_index, row in enumerate(rows):
        y = y0 + row_index
        for col_index, bit in enumerate(row):
            x = x0 + col_index
            if bit == "1":
                pu.set_pixel(x, y, rgb[0], rgb[1], rgb[2])
            else:
                pu.set_pixel(x, y, 0, 0, 0)
