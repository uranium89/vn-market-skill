#!/usr/bin/env python3
"""Small dependency free SVG chart renderer for the vn-market report.

Every function returns an SVG string. Nothing here touches the network and
nothing imports a third party package, so the report builds on any machine
that can run the CLI.

Vietnamese number conventions are used: dot for thousands, comma for decimals.
"""

import html
import math

INK = "#16202a"
MUTED = "#6b7a8c"
GRID = "#e3e8ee"
TEAL = "#0f766e"
COPPER = "#b45309"
RED = "#b91c1c"
BLUE = "#1d4ed8"


def esc(text):
    return html.escape(str(text), quote=True)


def vi_number(value, decimals=0):
    """1234567.891 -> '1.234.567,9' with Vietnamese separators."""
    if value is None:
        return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if not math.isfinite(number):
        return "n/a"
    text = ("{:.%df}" % decimals).format(number)
    whole, _, fraction = text.partition(".")
    sign = ""
    if whole.startswith("-"):
        sign, whole = "-", whole[1:]
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    out = sign + ".".join(groups)
    return out + ("," + fraction if fraction else "")


def fmt_vnd(value):
    """VND scaled to a readable unit, always labelled."""
    if value is None:
        return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if not math.isfinite(number):
        return "n/a"
    size = abs(number)
    if size >= 1e12:
        return vi_number(number / 1e12, 1) + " nghìn tỷ"
    if size >= 1e9:
        return vi_number(number / 1e9, 0) + " tỷ"
    if size >= 1e6:
        return vi_number(number / 1e6, 0) + " triệu"
    return vi_number(number, 0) + " đồng"


def fmt_pct(value, decimals=1):
    if value is None:
        return "n/a"
    return vi_number(value, decimals) + "%"


def fmt_x(value, decimals=2):
    if value is None:
        return "n/a"
    return vi_number(value, decimals) + "x"


def fmt_day(day):
    if not day:
        return "n/a"
    parts = str(day)[:10].split("-")
    return "%s/%s/%s" % (parts[2], parts[1], parts[0]) if len(parts) == 3 else str(day)


def nice_ticks(low, high, count=4):
    """Round tick positions that cover [low, high]."""
    if low is None or high is None or not math.isfinite(low) or not math.isfinite(high):
        return [0, 1]
    if high < low:
        low, high = high, low
    if math.isclose(low, high):
        pad = abs(low) * 0.1 or 1.0
        low, high = low - pad, high + pad
    span = high - low
    raw = span / max(count, 1)
    magnitude = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for step in (1, 2, 2.5, 5, 10):
        if raw <= step * magnitude:
            step *= magnitude
            break
    start = math.floor(low / step) * step
    end = math.ceil(high / step) * step
    count_steps = int(round((end - start) / step))
    ticks = [round(start + index * step, 10) for index in range(count_steps + 1)]
    if len(ticks) > 12:  # pathological range, fall back to four even steps
        ticks = [round(low + (high - low) * index / 4.0, 10) for index in range(5)]
    return ticks


def domain(values, zero=False):
    """Data range with padding. With zero=True the axis includes zero and does
    not cross it unless the data does, so an all positive series never shows a
    negative scale."""
    clean = [v for v in values if v is not None and math.isfinite(v)]
    if not clean:
        return (0, 1, False)
    low, high = min(clean), max(clean)
    if zero:
        low, high = min(low, 0), max(high, 0)
    if math.isclose(low, high):
        pad = abs(low) * 0.1 or 1.0
        low, high = low - pad, high + pad
    else:
        pad = (high - low) * 0.08
        low, high = low - pad, high + pad
    if zero:
        if min(clean) >= 0:
            low = max(low, 0.0)
        if max(clean) <= 0:
            high = min(high, 0.0)
    return (low, high, True)


_domain = domain  # kept for the tests written against the old name


def _x_positions(count, left, right, pad=0.0):
    if count <= 1:
        return [left + (right - left) / 2.0]
    span = (right - left) - pad * 2
    return [left + pad + span * index / (count - 1) for index in range(count)]


def svg_open(width, height, label):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="100%%" '
            'role="img" aria-label="%s" preserveAspectRatio="xMidYMid meet">' % (width, height, esc(label)))


def _axis(frame):
    left, right, top, bottom = frame["left"], frame["right"], frame["top"], frame["bottom"]
    return ('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="1"/>'
            % (left, top, left, bottom, right, bottom, GRID))


def line_chart(series, frame=None, height=220, width=680, y_fmt=None, zero=False, label_every=None):
    """series: [{'name': str, 'color': str, 'points': [(label, value), ...]}]"""
    y_fmt = y_fmt or (lambda v: vi_number(v, 0))
    frame = frame or {"left": 64, "right": width - 12, "top": 18, "bottom": height - 26}
    left, right, top, bottom = frame["left"], frame["right"], frame["top"], frame["bottom"]
    all_values = [value for item in series for _, value in item["points"]]
    low, high, has_data = domain(all_values, zero=zero)
    out = [svg_open(width, height, "biểu đồ đường")]
    if not has_data:
        out.append('<text x="%.1f" y="%.1f" fill="%s" font-size="12">Không có dữ liệu</text>'
                   % (left, (top + bottom) / 2, MUTED))
        out.append("</svg>")
        return "".join(out)
    ticks = nice_ticks(low, high, 4)
    low, high = min(low, ticks[0]), max(high, ticks[-1])
    for tick in ticks:
        y = bottom - (tick - low) / (high - low) * (bottom - top)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                   % (left, y, right, y, GRID))
        out.append('<text x="%.1f" y="%.1f" text-anchor="end" fill="%s" font-size="10" '
                   'dominant-baseline="middle">%s</text>' % (left - 6, y, MUTED, esc(y_fmt(tick))))
    labels = series[0]["points"] if series else []
    count = len(labels)
    xs = _x_positions(count, left, right)
    stride = label_every or max(1, count // 6)
    for index in range(0, count, stride):
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="10">%s</text>'
                   % (xs[index], bottom + 14, MUTED, esc(labels[index][0])))
    out.append(_axis(frame))
    for item in series:
        points = item["points"]
        segments, current = [], []
        for index, (_, value) in enumerate(points[:count]):
            if value is None or not isinstance(value, (int, float)) or not math.isfinite(value):
                if current:
                    segments.append(current)
                    current = []
                continue
            x = xs[index]
            y = bottom - (value - low) / (high - low) * (bottom - top)
            current.append((x, y))
        if current:
            segments.append(current)
        for segment in segments:
            if len(segment) > 1:
                path = " ".join("%.1f,%.1f" % point for point in segment)
                out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.8" '
                           'stroke-linejoin="round" stroke-linecap="round"/>' % (path, item["color"]))
            else:
                out.append('<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s"/>'
                           % (segment[0][0], segment[0][1], item["color"]))
        if segments and item.get("name"):
            last = segments[-1][-1]
            out.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (last[0], last[1], item["color"]))
    out.append("</svg>")
    return "".join(out)


def bar_chart(labels, series, frame=None, height=200, width=680, y_fmt=None, value_labels=True):
    """series: [{'name': str, 'color': str, 'values': [float|None, ...]}]"""
    y_fmt = y_fmt or (lambda v: vi_number(v, 0))
    frame = frame or {"left": 64, "right": width - 12, "top": 18, "bottom": height - 26}
    left, right, top, bottom = frame["left"], frame["right"], frame["top"], frame["bottom"]
    values = [value for item in series for value in item["values"]]
    low, high, has_data = domain(values, zero=True)
    out = [svg_open(width, height, "biểu đồ cột")]
    if not has_data:
        out.append('<text x="%.1f" y="%.1f" fill="%s" font-size="12">Không có dữ liệu</text>'
                   % (left, (top + bottom) / 2, MUTED))
        out.append("</svg>")
        return "".join(out)
    ticks = nice_ticks(low, high, 4)
    low, high = min(low, ticks[0]), max(high, ticks[-1])
    for tick in ticks:
        y = bottom - (tick - low) / (high - low) * (bottom - top)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                   % (left, y, right, y, GRID))
        out.append('<text x="%.1f" y="%.1f" text-anchor="end" fill="%s" font-size="10" '
                   'dominant-baseline="middle">%s</text>' % (left - 6, y, MUTED, esc(y_fmt(tick))))
    zero_y = bottom - (0 - low) / (high - low) * (bottom - top)
    slot = (right - left) / max(len(labels), 1)
    group_width = slot * 0.62
    bar_width = group_width / max(len(series), 1)
    for index, label in enumerate(labels):
        centre = left + slot * (index + 0.5)
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="10">%s</text>'
                   % (centre, bottom + 14, MUTED, esc(label)))
        for s_index, item in enumerate(series):
            value = item["values"][index] if index < len(item["values"]) else None
            if value is None or not isinstance(value, (int, float)) or not math.isfinite(value):
                continue
            x = centre - group_width / 2 + bar_width * s_index
            y = bottom - (value - low) / (high - low) * (bottom - top)
            y_top, bar_h = min(y, zero_y), abs(zero_y - y)
            if bar_h < 0.6:
                bar_h = 0.6
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" rx="1.5"/>'
                       % (x, y_top, max(bar_width - 1.5, 1), bar_h, item["color"]))
            if value_labels and len(labels) <= 10 and bar_width >= 28:
                label_y = max(y - 3, top + 9) if value >= 0 else min(y + 10, bottom - 2)
                out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="9">%s</text>'
                           % (x + bar_width / 2 - 0.75, label_y, MUTED, esc(y_fmt(value))))
    out.append(_axis(frame))
    out.append("</svg>")
    return "".join(out)


def scatter_chart(points, frame=None, height=260, width=680, x_fmt=None, y_fmt=None,
                  x_label="", y_label="", highlight=None):
    """points: [{'x': float, 'y': float, 'label': str, 'color': str|None}]"""
    x_fmt = x_fmt or (lambda v: vi_number(v, 1))
    y_fmt = y_fmt or (lambda v: vi_number(v, 1))
    frame = frame or {"left": 56, "right": width - 16, "top": 16, "bottom": height - 34}
    left, right, top, bottom = frame["left"], frame["right"], frame["top"], frame["bottom"]
    usable = [p for p in points if p.get("x") is not None and p.get("y") is not None
              and math.isfinite(p["x"]) and math.isfinite(p["y"])]
    out = [svg_open(width, height, "biểu đồ phân tán")]
    if not usable:
        out.append('<text x="%.1f" y="%.1f" fill="%s" font-size="12">Không có dữ liệu</text>'
                   % (left, (top + bottom) / 2, MUTED))
        out.append("</svg>")
        return "".join(out)
    x_ticks = nice_ticks(min(p["x"] for p in usable), max(p["x"] for p in usable), 5)
    y_ticks = nice_ticks(min(p["y"] for p in usable), max(p["y"] for p in usable), 4)
    x_low, x_high = x_ticks[0], x_ticks[-1]
    y_low, y_high = y_ticks[0], y_ticks[-1]
    for tick in y_ticks:
        y = bottom - (tick - y_low) / (y_high - y_low) * (bottom - top)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s"/>' % (left, y, right, y, GRID))
        out.append('<text x="%.1f" y="%.1f" text-anchor="end" fill="%s" font-size="10" '
                   'dominant-baseline="middle">%s</text>' % (left - 6, y, MUTED, esc(y_fmt(tick))))
    for tick in x_ticks:
        x = left + (tick - x_low) / (x_high - x_low) * (right - left)
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="10">%s</text>'
                   % (x, bottom + 14, MUTED, esc(x_fmt(tick))))
    out.append(_axis(frame))
    for point in usable:
        x = left + (point["x"] - x_low) / (x_high - x_low) * (right - left)
        y = bottom - (point["y"] - y_low) / (y_high - y_low) * (bottom - top)
        colour = point.get("color") or MUTED
        radius = 4.2 if point.get("label") == highlight else 3.0
        out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="0.85" stroke="#ffffff" '
                   'stroke-width="0.8"/>' % (x, y, radius, colour))
        if point.get("label") == highlight:
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="10" '
                       'font-weight="600">%s</text>' % (x, y - 8, INK, esc(point["label"])))
    out.append('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s" font-size="10">%s</text>'
               % ((left + right) / 2, height - 2, MUTED, esc(x_label)))
    out.append('<text x="10" y="%.1f" text-anchor="middle" fill="%s" font-size="10" '
               'transform="rotate(-90 10 %.1f)">%s</text>' % ((top + bottom) / 2, MUTED, (top + bottom) / 2, esc(y_label)))
    out.append("</svg>")
    return "".join(out)


def sparkline(values, width=96, height=30, color=TEAL):
    clean = [v for v in values if isinstance(v, (int, float)) and math.isfinite(v)]
    if len(clean) < 2:
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"></svg>' % (
            width, height, width, height)
    low, high = min(clean), max(clean)
    if math.isclose(low, high):
        low, high = low - 1, high + 1
    points = []
    for index, value in enumerate(values):
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            continue
        x = 2 + (width - 4) * index / max(len(values) - 1, 1)
        y = height - 3 - (value - low) / (high - low) * (height - 6)
        points.append((x, y))
    if len(points) < 2:
        return ""
    path = " ".join("%.1f,%.1f" % point for point in points)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="1.4" stroke-linejoin="round"/>'
            '<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s"/></svg>'
            % (width, height, width, height, path, color, points[-1][0], points[-1][1], color))
