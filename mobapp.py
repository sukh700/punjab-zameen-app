import datetime
import math
import os
import flet as ft
from fpdf import FPDF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE_DIR, "Raavi.ttf")


def fix_punjabi(text):
    if not text:
        return ""
    return str(text)


def btn_style(bg_color, fg_color=ft.colors.WHITE):
    return ft.ButtonStyle(bgcolor=bg_color, color=fg_color, padding=ft.padding.symmetric(horizontal=12, vertical=8))


def main(page: ft.Page):
    page.title = "ਪੰਜਾਬ ਜ਼ਮੀਨ ਮਾਸਟਰ V61.0"
    page.scroll = ft.ScrollMode.ADAPTIVE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 8

    running_total_marla = 0.0
    calculation_history = ft.Column(spacing=8)
    history_data = []
    MY_MOB = "9592571715"

    def show_snack(msg, bg=ft.colors.GREEN_700):
        page.open(ft.SnackBar(content=ft.Text(msg, color=ft.colors.WHITE), bgcolor=bg))

    def to_karm(k, f, i, s):
        try:
            return (
                float(k or 0)
                + (float(f or 0) / 5.5)
                + (float(i or 0) / 66)
                + (float(s or 0) / 528)
            )
        except Exception:
            return 0.0

    def from_karm(total_karm):
        if total_karm <= 0:
            return "0K"
        total_sut = round(total_karm * 528)
        k, rem = divmod(total_sut, 528)
        f, rem = divmod(rem, 96)
        i, s = divmod(rem, 8)
        parts = []
        if k > 0:
            parts.append(f"{int(k)}K")
        if f > 0:
            parts.append(f"{int(f)}F")
        if i > 0:
            parts.append(f"{int(i)}I")
        if s > 0:
            parts.append(f"{int(s)}S")
        return " ".join(parts) if parts else "0K"

    pk = (
        lambda x: from_karm(x)
        .replace("K", " Karm")
        .replace("F", " Feet")
        .replace("I", " Inch")
        .replace("S", " Sut")
    )

    def format_area_full(total_marla):
        abs_m = abs(total_marla)
        ki, rem = divmod(round(abs_m * 9), 1440)
        ka, rem = divmod(rem, 180)
        ma, sa = divmod(rem, 9)

        txt = []
        if ki > 0:
            txt.append(f"{int(ki)} ਕਿੱਲਾ")
        if ka > 0:
            txt.append(f"{int(ka)} ਕਨਾਲ")
        if ma > 0:
            txt.append(f"{int(ma)} ਮਰਲਾ")
        if sa > 0:
            txt.append(f"{round(sa, 2)} ਸਰਸਾਈ")

        res_str = " ".join(txt) if txt else "0 ਮਰਲਾ"
        gaz = round(abs_m * 30.25, 1)
        return f"{res_str} | {gaz} ਗਜ਼"

    def clear_fields(fields_list):
        for field in fields_list:
            field.value = ""
        page.update()

    def clean_caps(text):
        if not text:
            return "N/A"
        return " ".join(word.capitalize() for word in str(text).split())

    def format_input_caps(e):
        if e.control.value:
            current_text = e.control.value
            new_text = " ".join(w.capitalize() for w in current_text.split(" "))
            if current_text != new_text:
                e.control.value = new_text
                e.control.update()

    def validate_phone(e):
        digits = "".join(filter(str.isdigit, e.control.value))[:10]
        if e.control.value != digits:
            e.control.value = digits
            e.control.update()

    # --- Customer Fields (Mobile-friendly full width) ---
    c_name = ft.TextField(label="ਨਾਮ / Name", dense=True, on_change=format_input_caps)
    c_father_name = ft.TextField(label="ਪਿਤਾ ਦਾ ਨਾਮ / Father", dense=True, on_change=format_input_caps)
    c_grandfather_name = ft.TextField(label="ਦਾਦੇ ਦਾ ਨਾਮ / G.Father", dense=True, on_change=format_input_caps)
    c_address = ft.TextField(label="ਪਤਾ / Address", dense=True, on_change=format_input_caps)
    c_phone = ft.TextField(label="ਮੋਬਾਈਲ / Mobile", dense=True, keyboard_type=ft.KeyboardType.NUMBER, on_change=validate_phone)
    c_district = ft.Dropdown(
        label="ਜ਼ਿਲ੍ਹਾ / District",
        dense=True,
        options=[
            ft.dropdown.Option(d)
            for d in [
                "Amritsar", "Barnala", "Bathinda", "Faridkot", "Fatehgarh Sahib",
                "Fazilka", "Ferozepur", "Gurdaspur", "Hoshiarpur", "Jalandhar",
                "Kapurthala", "Ludhiana", "Malerkotla", "Mansa", "Moga",
                "Pathankot", "Patiala", "Rupnagar", "S.A.S Nagar (Mohali)",
                "Sangrur", "Shaheed Bhagat Singh Nagar", "Sri Muktsar Sahib", "Tarn Taran",
            ]
        ],
    )

    grand_total_display = ft.Text(
        "ਕੁੱਲ ਰਕਬਾ: 0 ਮਰਲਾ | 0.0 ਗਜ਼", size=17, weight="bold", color=ft.colors.BLUE_800
    )

    def refresh_total_display():
        nonlocal running_total_marla
        if abs(running_total_marla) < 0.0001:
            running_total_marla = 0.0
        grand_total_display.value = f"ਕੁੱਲ ਰਕਬਾ: {format_area_full(running_total_marla)}"

    def update_history(val, label, detail, is_info=False):
        nonlocal running_total_marla
        if not is_info and round(val, 4) == 0 and "Tool" not in label:
            return
        if not is_info:
            running_total_marla += val
        area_txt = format_area_full(val) if (not is_info and val != 0) else ""
        entry_str = f"{label} | {detail} | {area_txt}"
        history_data.insert(0, entry_str)

        entry = ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(label, weight="bold", size=13, color=ft.colors.GREEN_700 if val >= 0 else ft.colors.RED_700),
                            ft.Text(f"ਵੇਰਵਾ: {detail}", size=11, italic=True),
                            ft.Text(area_txt, size=12, weight="bold") if not is_info else ft.Container(),
                        ],
                        expand=True,
                        spacing=2,
                    ),
                    ft.IconButton(
                        ft.icons.DELETE_OUTLINE,
                        icon_color=ft.colors.RED_700,
                        on_click=lambda _, v=val, d_str=entry_str, info=is_info: remove_entry(v, entry, d_str, info),
                    ),
                ]
            ),
            padding=8,
            border=ft.border.all(1, "#e0e0e0"),
            border_radius=8,
            bgcolor=ft.colors.WHITE,
        )
        calculation_history.controls.insert(0, entry)
        refresh_total_display()
        page.update()

    def remove_entry(val, control, data_str, is_info):
        nonlocal running_total_marla
        if not is_info:
            running_total_marla -= val
        if control in calculation_history.controls:
            calculation_history.controls.remove(control)
        if data_str in history_data:
            history_data.remove(data_str)
        refresh_total_display()
        page.update()

    def clear_all_history(e):
        nonlocal running_total_marla
        running_total_marla = 0.0
        calculation_history.controls.clear()
        history_data.clear()
        refresh_total_display()
        page.update()

    async def generate_pdf(e):
        try:
            if not os.path.exists(FONT_PATH):
                show_snack("Raavi.ttf ਫਾਈਲ ਨਹੀਂ ਮਿਲੀ", ft.colors.RED_700)
                return

            pdf = FPDF()
            pdf.add_font("Raavi", "", FONT_PATH)
            pdf.add_font("Raavi", "B", FONT_PATH)
            pdf.add_page()

            pdf.set_font("Raavi", "B", 18)
            pdf.cell(190, 10, text=fix_punjabi("SUKH LAND SOLUTIONS"), align="C")
            pdf.ln(8)
            pdf.set_font("Raavi", "B", 11)
            pdf.cell(190, 6, text=fix_punjabi("ਸੰਪਰਕ: 95925-71715"), align="C")
            pdf.ln(10)

            current_date = datetime.datetime.now().strftime("%d-%m-%Y %I:%M %p")
            details = [
                ("ਨਾਮ", clean_caps(c_name.value), "ਪਤਾ", clean_caps(c_address.value)),
                ("ਪਿਤਾ", clean_caps(c_father_name.value), "ਜ਼ਿਲ੍ਹਾ", c_district.value or "xxxxxx"),
                ("ਦਾਦਾ", clean_caps(c_grandfather_name.value), "ਮੋਬਾਈਲ", c_phone.value or "xxxxxx"),
            ]
            for n, v, p, pv in details:
                pdf.set_font("Raavi", "B", 10)
                pdf.cell(22, 7, text=fix_punjabi(f"{n}:"))
                pdf.set_font("Raavi", "", 10)
                pdf.cell(73, 7, text=fix_punjabi(str(v)))
                pdf.set_font("Raavi", "B", 10)
                pdf.cell(22, 7, text=fix_punjabi(f"{p}:"))
                pdf.set_font("Raavi", "", 10)
                pdf.cell(73, 7, text=fix_punjabi(str(pv)))
                pdf.ln(7)

            pdf.set_font("Raavi", "", 8)
            pdf.cell(190, 6, text=fix_punjabi(f"ਮਿਤੀ: {current_date}"), align="R")
            pdf.ln(8)

            pdf.set_font("Raavi", "B", 12)
            pdf.multi_cell(
                190, 10, text=fix_punjabi(f"ਕੁੱਲ ਰਕਬਾ: {format_area_full(running_total_marla)}"), border=1, align="C"
            )
            pdf.ln(6)

            for entry_str in history_data:
                parts = entry_str.split(" | ")
                if len(parts) >= 3:
                    pdf.set_font("Raavi", "", 9)
                    pdf.cell(35, 8, text=fix_punjabi(parts[0]), border=1, align="C")
                    pdf.cell(70, 8, text=fix_punjabi(parts[1]), border=1, align="L")
                    pdf.cell(85, 8, text=fix_punjabi(parts[2]), border=1, align="L")
                    pdf.ln(8)

            pdf_bytes = bytes(pdf.output())
            file_picker = ft.FilePicker()

            async def on_save_result(e_picker: ft.FilePickerResultEvent):
                if e_picker.path:
                    with open(e_picker.path, "wb") as f:
                        f.write(pdf_bytes)
                    if page.platform == ft.PagePlatform.WINDOWS:
                        os.startfile(e_picker.path)
                    show_snack("PDF ਸੇਵ ਹੋ ਗਈ!")

            file_picker.on_result = on_save_result
            if file_picker not in page.overlay:
                page.overlay.append(file_picker)
            page.update()

            await file_picker.save_file(
                file_name=f"Report_{datetime.datetime.now().strftime('%H%M%S')}.pdf",
                src_bytes=pdf_bytes,
            )
        except Exception as ex:
            show_snack(f"PDF ਗਲਤੀ: {str(ex)}", ft.colors.RED_700)

    def urow():
        labels = [("K", "ਕਰਮ"), ("F", "ਫੁੱਟ"), ("I", "ਇੰਚ"), ("S", "ਸੂਤ")]
        return [
            ft.TextField(
                label=short,
                hint_text=full,
                width=66,
                height=44,
                text_size=12,
                border_radius=8,
                border_color=ft.colors.BLUE_700,
                focused_border_color=ft.colors.GREEN_600,
                dense=True,
                text_align=ft.TextAlign.CENTER,
                keyboard_type=ft.KeyboardType.NUMBER,
                content_padding=6,
            )
            for short, full in labels
        ]

    # --- Inputs ---
    sh_kila = ft.TextField(label="ਕਿੱਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER)
    sh_kanal = ft.TextField(label="ਕਨਾਲ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER)
    sh_marla = ft.TextField(label="ਮਰਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER)
    sh_sarsai = ft.TextField(label="ਸਰਸਾਈ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER)

    sh_num = ft.TextField(label="ਉੱਪਰਲਾ ਅੰਕ", width=115, height=44, border_radius=8, text_size=12, keyboard_type=ft.KeyboardType.NUMBER)
    sh_den = ft.TextField(label="ਹੇਠਲਾ ਅੰਕ", width=115, height=44, border_radius=8, text_size=12, keyboard_type=ft.KeyboardType.NUMBER)

    sell_kila = ft.TextField(label="ਕਿੱਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, border_color="orange", keyboard_type=ft.KeyboardType.NUMBER)
    sell_kanal = ft.TextField(label="ਕਨਾਲ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, border_color="orange", keyboard_type=ft.KeyboardType.NUMBER)
    sell_marla = ft.TextField(label="ਮਰਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, border_color="orange", keyboard_type=ft.KeyboardType.NUMBER)
    sell_sarsai = ft.TextField(label="ਸਰਸਾਈ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, border_color="orange", keyboard_type=ft.KeyboardType.NUMBER)

    sh_res_txt = ft.Text("", weight="bold", size=14)

    r1, r2 = urow(), urow()
    for f in r1:
        f.label = f"ਲੰਬ {f.label}"
    for f in r2:
        f.label = f"ਚੌੜ {f.label}"

    t1, t2, t3 = urow(), urow(), urow()
    for f in t1:
        f.label = f"ਬ1 {f.label}"
    for f in t2:
        f.label = f"ਬ2 {f.label}"
    for f in t3:
        f.label = f"ਬ3 {f.label}"

    c1, c2, c3, c4 = urow(), urow(), urow(), urow()
    for f in c1:
        f.label = f"ਬ1 {f.label}"
    for f in c2:
        f.label = f"ਬ2 {f.label}"
    for f in c3:
        f.label = f"ਬ3 {f.label}"
    for f in c4:
        f.label = f"ਬ4 {f.label}"

    man_f = [
        ft.TextField(label="ਕਿੱਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਕਨਾਲ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਮਰਲਾ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਸਰਸਾਈ", width=66, height=44, border_radius=8, text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
    ]

    g1, g2 = urow(), urow()
    for f in g1:
        f.label = f"ਅਧ {f.label}"
    for f in g2:
        f.label = f"ਲੰਬ {f.label}"

    sf_total = [
        ft.TextField(label="ਕਿੱਲਾ", width=66, height=44, border_color="purple", text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਕਨਾਲ", width=66, height=44, border_color="purple", text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਮਰਲਾ", width=66, height=44, border_color="purple", text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
        ft.TextField(label="ਸਰਸਾਈ", width=66, height=44, border_color="purple", text_size=12, content_padding=6, keyboard_type=ft.KeyboardType.NUMBER),
    ]
    sf_b1, sf_b2, sf_b3 = urow(), urow(), urow()
    for f in sf_b1:
        f.label = f"ਸਾਂਝੀ {f.label}"
    for f in sf_b2:
        f.label = f"ਦੂਜੀ {f.label}"
    for f in sf_b3:
        f.label = f"ਤੀਜੀ {f.label}"

    rect_res_label = ft.Text("ਨਤੀਜਾ: 0", size=14, color="blue", weight="bold", selectable=True)
    tri_res_label = ft.Text("ਨਤੀਜਾ: 0", size=14, color="blue", weight="bold", selectable=True)
    quad_res_label = ft.Text("ਨਤੀਜਾ: 0", size=14, color="blue", weight="bold", selectable=True)
    man_res_label = ft.Text("ਨਤੀਜਾ: 0", size=14, color="blue", weight="bold", selectable=True)
    gunya_res_label = ft.Text("ਨਤੀਜਾ: 0", size=14, color="purple", weight="bold", selectable=True)
    sf_b2_res = ft.Text("", size=14, color="red", weight="bold", selectable=True)
    sf_b3_res = ft.Text("", size=14, color="red", weight="bold", selectable=True)
    sf_b4_res = ft.Text("", size=14, color="red", weight="bold", selectable=True)

    def process_fraction_logic(is_add):
        try:
            k, kn, m, s = sh_kila.value or "0", sh_kanal.value or "0", sh_marla.value or "0", sh_sarsai.value or "0"
            num, den = sh_num.value or "1", sh_den.value or "1"
            if float(den) == 0:
                sh_res_txt.value = "❌ ਹੇਠਲਾ ਅੰਕ 0 ਨਹੀਂ ਹੋ ਸਕਦਾ"
                sh_res_txt.color = ft.colors.RED_700
                page.update()
                return
            total_m = float(k) * 160 + float(kn) * 20 + float(m) + float(s) / 9
            share_marla = round((total_m * float(num)) / float(den), 4)
            if share_marla > 0:
                detail_txt = f"{k}K-{kn}Kn-{m}M-{s}S ({num}/{den})"
                update_history(share_marla if is_add else -share_marla, "Share (+)" if is_add else "Share (-)", detail_txt)
                sh_res_txt.value = f"✅ ਸੇਵ: {format_area_full(share_marla)}"
                sh_res_txt.color = ft.colors.BLUE_700
                clear_fields([sh_kila, sh_kanal, sh_marla, sh_sarsai, sh_num, sh_den])
            page.update()
        except Exception:
            sh_res_txt.value = "❌ ਅੰਕ ਸਹੀ ਭਰੋ"
            sh_res_txt.color = ft.colors.RED_700
            page.update()

    def registry_sale_logic(e):
        try:
            tk, tkn, tm, ts = sh_kila.value or "0", sh_kanal.value or "0", sh_marla.value or "0", sh_sarsai.value or "0"
            sk, skn, sm, ss = sell_kila.value or "0", sell_kanal.value or "0", sell_marla.value or "0", sell_sarsai.value or "0"
            total_m = float(tk) * 160 + float(tkn) * 20 + float(tm) + float(ts) / 9
            sold_m = float(sk) * 160 + float(skn) * 20 + float(sm) + float(ss) / 9
            if total_m == 0 or sold_m == 0:
                sh_res_txt.value = "⚠️ ਕੁੱਲ ਅਤੇ ਵੇਚਿਆ ਰਕਬਾ ਭਰੋ"
                sh_res_txt.color = ft.colors.RED_700
                page.update()
                return
            if sold_m > total_m + 0.0001:
                sh_res_txt.value = "❌ ਵੇਚਿਆ ਰਕਬਾ ਮਾਲਕੀ ਤੋਂ ਵੱਧ ਹੈ!"
                sh_res_txt.color = ft.colors.RED_700
                page.update()
                return
            n, d = int(round(sold_m * 9)), int(round(total_m * 9))
            common = math.gcd(n, d)
            fraction = f"{n // common}/{d // common}"
            update_history(-sold_m, "Registry Sale", f"Malki:({tk}K-{tkn}Kn-{tm}M) Sold:({sk}K-{skn}Kn-{sm}M)")
            sh_res_txt.value = f"📜 ਹਿੱਸਾ: {fraction}"
            sh_res_txt.color = ft.colors.ORANGE_700
            clear_fields([sh_kila, sh_kanal, sh_marla, sh_sarsai, sell_kila, sell_kanal, sell_marla, sell_sarsai])
            page.update()
        except Exception as ex:
            sh_res_txt.value = f"❌ {str(ex)}"
            sh_res_txt.color = ft.colors.RED_700
            page.update()

    def find_missing_side(e):
        try:
            k, kn, m, s = [float(f.value or 0) for f in sf_total]
            target_sq_karm = (k * 160 + kn * 20 + m + s / 9) * 9
            b1, b2, b3 = to_karm(*[f.value for f in sf_b1]), to_karm(*[f.value for f in sf_b2]), to_karm(*[f.value for f in sf_b3])
            sf_b2_res.value = sf_b3_res.value = sf_b4_res.value = ""
            res_karm, label = 0.0, ""
            if b1 > 0 and b2 == 0:
                res_karm, label = target_sq_karm / b1, "2nd Side"
            elif b1 > 0 and b2 > 0 and b3 == 0:
                res_karm, label = (target_sq_karm * 2) / b1, "3rd Side"
            elif b1 > 0 and b3 > 0:
                avg_w = (b1 + b2) / 2 if b2 > 0 else b1
                res_karm, label = ((target_sq_karm / avg_w) * 2) - b3, "4th Side"
            if res_karm > 0:
                proper = from_karm(res_karm)
                if label == "2nd Side":
                    sf_b2_res.value = f"ਦੂਜੀ ਬਾਹੀ: {proper}"
                elif label == "3rd Side":
                    sf_b3_res.value = f"ਤੀਜੀ ਬਾਹੀ: {proper}"
                elif label == "4th Side":
                    sf_b4_res.value = f"ਚੌਥੀ ਬਾਹੀ: {proper}"
                update_history(0, f"Shafi ({label})", f"Missing {label}: {proper}", False)
            page.update()
        except Exception:
            sf_b2_res.value = "❌ ਗਲਤ ਡਾਟਾ"
            page.update()

    conv_input = ft.TextField(label="ਨੰਬਰ", width=110, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
    conv_res = ft.Text("", size=14, color="blue", weight="bold")
    conv_dropdown = ft.Dropdown(
        label="ਇਕਾਈ ਚੁਣੋ",
        width=210,
        dense=True,
        options=[
            ft.dropdown.Option(u)
            for u in [
                "Karm to Feet", "Feet to Karm", "Feet to Inch", "Inch to Feet",
                "Gaz to Feet", "Feet to Gaz", "Meter to Feet", "Feet to Meter",
                "Kila to Kanal", "Kanal to Kila", "Kila to Marla", "Marla to Kila",
                "Kanal to Marla", "Marla to Kanal", "Marla to Sarsai", "Sarsai to Marla",
                "Marla to Gaz", "Gaz to Marla", "Marla to Sq.Ft",
            ]
        ],
    )

    def convert_units(e):
        try:
            if not conv_input.value or not conv_dropdown.value:
                conv_res.value = "⚠️ ਨੰਬਰ ਅਤੇ ਇਕਾਈ ਭਰੋ"
                page.update()
                return
            val = float(conv_input.value)
            u = conv_dropdown.value
            rules = {
                "Karm to Feet": f"{val} Karm = {val * 5.5:.2f} Feet",
                "Feet to Karm": f"{val} Feet = {val / 5.5:.3f} Karm",
                "Feet to Inch": f"{val} Feet = {val * 12:.0f} Inch",
                "Inch to Feet": f"{val} Inch = {val / 12:.2f} Feet",
                "Gaz to Feet": f"{val} Gaz = {val * 3:.0f} Feet",
                "Feet to Gaz": f"{val} Feet = {val / 3:.2f} Gaz",
                "Meter to Feet": f"{val} Meter = {val * 3.281:.2f} Feet",
                "Feet to Meter": f"{val} Feet = {val / 3.281:.2f} Meter",
                "Kila to Kanal": f"{val} Kila = {val * 8:.0f} Kanal",
                "Kanal to Kila": f"{val} Kanal = {val / 8:.3f} Kila",
                "Kila to Marla": f"{val} Kila = {val * 160:.0f} Marla",
                "Marla to Kila": f"{val} Marla = {val / 160:.4f} Kila",
                "Kanal to Marla": f"{val} Kanal = {val * 20:.0f} Marla",
                "Marla to Kanal": f"{val} Marla = {val / 20:.2f} Kanal",
                "Marla to Sarsai": f"{val} Marla = {val * 9:.0f} Sarsai",
                "Sarsai to Marla": f"{val} Sarsai = {val / 9:.3f} Marla",
                "Marla to Gaz": f"{val} Marla = {val * 30.25:.2f} Gaz",
                "Gaz to Marla": f"{val} Gaz = {val / 30.25:.2f} Marla",
                "Marla to Sq.Ft": f"{val} Marla = {val * 272.25:.2f} Sq.Ft",
            }
            conv_res.value = f"ਨਤੀਜਾ: {rules.get(u, '')}"
            page.update()
        except ValueError:
            conv_res.value = "❌ ਸਿਰਫ਼ ਅੰਕ ਭਰੋ"
            page.update()

    page.add(
        ft.Row(
            [
                ft.Text("ਪੰਜਾਬ ਜ਼ਮੀਨ ਮਾਸਟਰ", size=18, weight="bold", color="green"),
                ft.IconButton(ft.icons.PICTURE_AS_PDF, on_click=generate_pdf, icon_color="red"),
            ],
            alignment="spaceBetween",
        ),
        ft.Container(
            padding=10,
            bgcolor="#f0f4f8",
            border_radius=10,
            content=ft.Column([c_name, c_father_name, c_grandfather_name, c_address, c_district, c_phone], spacing=8),
        ),
        grand_total_display,
        ft.ExpansionTile(
            title=ft.Text("📜 ਹਿੱਸਾ ਅਤੇ ਰਜਿਸਟਰੀ", weight="bold", size=14, color=ft.colors.BLUE_800),
            maintain_state=True,
            controls=[
                ft.Container(
                    padding=10,
                    bgcolor=ft.colors.WHITE,
                    border_radius=8,
                    content=ft.Column(
                        [
                            ft.Text("ਕੁੱਲ ਰਕਬਾ:", size=12, weight="bold"),
                            ft.Row([sh_kila, sh_kanal, sh_marla, sh_sarsai], spacing=4, wrap=True),
                            ft.Row([sh_num, ft.Text("/", size=22), sh_den], spacing=6),
                            ft.Row(
                                [
                                    ft.FilledButton("ਜੋੜੋ (+)", on_click=lambda _: process_fraction_logic(True), style=btn_style(ft.colors.GREEN_700)),
                                    ft.FilledButton("ਕੱਢੋ (-)", on_click=lambda _: process_fraction_logic(False), style=btn_style(ft.colors.RED_700)),
                                ],
                                spacing=8,
                            ),
                            ft.Divider(),
                            ft.Text("ਵੇਚਿਆ ਰਕਬਾ (Sale):", size=12, weight="bold"),
                            ft.Row([sell_kila, sell_kanal, sell_marla, sell_sarsai], spacing=4, wrap=True),
                            ft.FilledButton("ਹਿੱਸਾ ਕੱਢੋ", on_click=registry_sale_logic, style=btn_style(ft.colors.ORANGE_800)),
                            sh_res_txt,
                        ],
                        spacing=8,
                    ),
                )
            ],
        ),
        ft.ExpansionTile(
            title=ft.Text("🔢 ਮੈਨੂਅਲ ਜੋੜੋ/ਘਟਾਓ", weight="bold", size=14, color="green"),
            controls=[
                ft.Container(
                    padding=10,
                    content=ft.Column(
                        [
                            ft.Row(man_f, spacing=4, wrap=True),
                            ft.Row(
                                [
                                    ft.FilledButton(
                                        "ਜੋੜੋ (+)",
                                        style=btn_style(ft.colors.GREEN_700),
                                        on_click=lambda _: (
                                            (
                                                lambda v: (
                                                    update_history(v, "Manual", format_area_full(v)),
                                                    setattr(man_res_label, "value", f"ਨਤੀਜਾ: {format_area_full(v)}"),
                                                )
                                            )(float(man_f[0].value or 0) * 160 + float(man_f[1].value or 0) * 20 + float(man_f[2].value or 0) + float(man_f[3].value or 0) / 9),
                                            clear_fields(man_f),
                                            page.update(),
                                        ),
                                    ),
                                    ft.FilledButton(
                                        "ਘਟਾਓ (-)",
                                        style=btn_style(ft.colors.RED_700),
                                        on_click=lambda _: (
                                            (
                                                lambda v: (
                                                    update_history(-v, "Manual", format_area_full(v)),
                                                    setattr(man_res_label, "value", f"ਨਤੀਜਾ: -{format_area_full(v)}"),
                                                )
                                            )(float(man_f[0].value or 0) * 160 + float(man_f[1].value or 0) * 20 + float(man_f[2].value or 0) + float(man_f[3].value or 0) / 9),
                                            clear_fields(man_f),
                                            page.update(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            man_res_label,
                        ],
                        spacing=8,
                    ),
                )
            ],
        ),
        ft.ExpansionTile(
            title=ft.Text("📐 ਨਕਸ਼ੇ ਅਤੇ ਹਿਸਾਬ", weight="bold", size=14, color="blue"),
            controls=[
                ft.Container(
                    padding=10,
                    content=ft.Column(
                        [
                            ft.Text("ਦੋ ਬਾਹੀਆਂ (Rectangle):", weight="bold", size=12),
                            ft.Row(r1, spacing=4, wrap=True),
                            ft.Row(r2, spacing=4, wrap=True),
                            ft.Row(
                                [
                                    ft.FilledButton(
                                        "+",
                                        style=btn_style(ft.colors.GREEN_700),
                                        on_click=lambda _: (
                                            (
                                                lambda s1, s2: (
                                                    update_history((s1 * s2) / 9, "Rectangle", f"{from_karm(s1)} x {from_karm(s2)}"),
                                                    setattr(rect_res_label, "value", f"ਨਤੀਜਾ: {format_area_full((s1 * s2) / 9)}"),
                                                )
                                            )(to_karm(*[f.value for f in r1]), to_karm(*[f.value for f in r2])),
                                            clear_fields(r1 + r2),
                                            page.update(),
                                        ),
                                    ),
                                    ft.FilledButton(
                                        "-",
                                        style=btn_style(ft.colors.RED_700),
                                        on_click=lambda _: (
                                            (
                                                lambda s1, s2: (
                                                    update_history(-(s1 * s2) / 9, "Rectangle", f"{from_karm(s1)} x {from_karm(s2)}"),
                                                    setattr(rect_res_label, "value", f"ਨਤੀਜਾ: -{format_area_full((s1 * s2) / 9)}"),
                                                )
                                            )(to_karm(*[f.value for f in r1]), to_karm(*[f.value for f in r2])),
                                            clear_fields(r1 + r2),
                                            page.update(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            rect_res_label,
                            ft.Divider(),
                            ft.Text("ਤਿੰਨ ਬਾਹੀਆਂ (Triangle):", weight="bold", size=12),
                            ft.Row(t1, spacing=4, wrap=True),
                            ft.Row(t2, spacing=4, wrap=True),
                            ft.Row(t3, spacing=4, wrap=True),
                            ft.Row(
                                [
                                    ft.FilledButton(
                                        "+",
                                        style=btn_style(ft.colors.GREEN_700),
                                        on_click=lambda _: (
                                            (
                                                lambda s1, s2, s3: (
                                                    (
                                                        lambda s: (
                                                            update_history(
                                                                math.sqrt(s * (s - s1) * (s - s2) * (s - s3)) / 9,
                                                                "Triangle",
                                                                f"{from_karm(s1)}, {from_karm(s2)}, {from_karm(s3)}",
                                                            ),
                                                            setattr(
                                                                tri_res_label,
                                                                "value",
                                                                f"ਨਤੀਜਾ: {format_area_full(math.sqrt(s * (s - s1) * (s - s2) * (s - s3)) / 9)}",
                                                            ),
                                                        )
                                                        if (s1 + s2 > s3 and s1 + s3 > s2 and s2 + s3 > s1)
                                                        else setattr(tri_res_label, "value", "ਤਿਕੋਣ ਨਹੀਂ ਬਣ ਸਕਦਾ!")
                                                    )((s1 + s2 + s3) / 2)
                                                )
                                            )(to_karm(*[f.value for f in t1]), to_karm(*[f.value for f in t2]), to_karm(*[f.value for f in t3])),
                                            clear_fields(t1 + t2 + t3),
                                            page.update(),
                                        ),
                                    ),
                                    ft.FilledButton(
                                        "-",
                                        style=btn_style(ft.colors.RED_700),
                                        on_click=lambda _: (
                                            (
                                                lambda s1, s2, s3: (
                                                    (
                                                        lambda s: (
                                                            update_history(
                                                                -(math.sqrt(s * (s - s1) * (s - s2) * (s - s3)) / 9),
                                                                "Triangle",
                                                                f"{from_karm(s1)}, {from_karm(s2)}, {from_karm(s3)}",
                                                            ),
                                                            setattr(
                                                                tri_res_label,
                                                                "value",
                                                                f"ਨਤੀਜਾ: -{format_area_full(math.sqrt(s * (s - s1) * (s - s2) * (s - s3)) / 9)}",
                                                            ),
                                                        )
                                                        if (s1 + s2 > s3 and s1 + s3 > s2 and s2 + s3 > s1)
                                                        else setattr(tri_res_label, "value", "ਤਿਕੋਣ ਨਹੀਂ ਬਣ ਸਕਦਾ!")
                                                    )((s1 + s2 + s3) / 2)
                                                )
                                            )(to_karm(*[f.value for f in t1]), to_karm(*[f.value for f in t2]), to_karm(*[f.value for f in t3])),
                                            clear_fields(t1 + t2 + t3),
                                            page.update(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            tri_res_label,
                            ft.Divider(),
                            ft.Text("ਚਾਰ ਬਾਹੀਆਂ (4-Side Avg):", weight="bold", size=12),
                            ft.Row(c1, spacing=4, wrap=True),
                            ft.Row(c2, spacing=4, wrap=True),
                            ft.Row(c3, spacing=4, wrap=True),
                            ft.Row(c4, spacing=4, wrap=True),
                            ft.Row(
                                [
                                    ft.FilledButton(
                                        "+",
                                        style=btn_style(ft.colors.GREEN_700),
                                        on_click=lambda _: (
                                            (
                                                lambda l1, l2, w1, w2: (
                                                    update_history(
                                                        (((l1 + l2) / 2) * ((w1 + w2) / 2)) / 9,
                                                        "4-Side",
                                                        f"L:({from_karm(l1)},{from_karm(l2)}) W:({from_karm(w1)},{from_karm(w2)})",
                                                    ),
                                                    setattr(
                                                        quad_res_label,
                                                        "value",
                                                        f"ਨਤੀਜਾ: {format_area_full((((l1 + l2) / 2) * ((w1 + w2) / 2)) / 9)}",
                                                    ),
                                                )
                                            )(to_karm(*[f.value for f in c1]), to_karm(*[f.value for f in c2]), to_karm(*[f.value for f in c3]), to_karm(*[f.value for f in c4])),
                                            clear_fields(c1 + c2 + c3 + c4),
                                            page.update(),
                                        ),
                                    ),
                                    ft.FilledButton(
                                        "-",
                                        style=btn_style(ft.colors.RED_700),
                                        on_click=lambda _: (
                                            (
                                                lambda l1, l2, w1, w2: (
                                                    update_history(
                                                        -((((l1 + l2) / 2) * ((w1 + w2) / 2)) / 9),
                                                        "4-Side",
                                                        f"L:({from_karm(l1)},{from_karm(l2)}) W:({from_karm(w1)},{from_karm(w2)})",
                                                    ),
                                                    setattr(
                                                        quad_res_label,
                                                        "value",
                                                        f"ਨਤੀਜਾ: -{format_area_full((((l1 + l2) / 2) * ((w1 + w2) / 2)) / 9)}",
                                                    ),
                                                )
                                            )(to_karm(*[f.value for f in c1]), to_karm(*[f.value for f in c2]), to_karm(*[f.value for f in c3]), to_karm(*[f.value for f in c4])),
                                            clear_fields(c1 + c2 + c3 + c4),
                                            page.update(),
                                        ),
                                    ),
                                ],
                                spacing=8,
                            ),
                            quad_res_label,
                        ],
                        spacing=8,
                    ),
                )
            ],
        ),
        ft.ExpansionTile(
            title=ft.Text("🛠️ ਗੁਨੀਆ ਅਤੇ ਗੁੰਮ ਬਾਹੀ", weight="bold", size=14, color="indigo"),
            controls=[
                ft.Container(
                    padding=10,
                    content=ft.Column(
                        [
                            ft.Text("ਗੁਨੀਆ (Diagonal):", weight="bold", size=12),
                            ft.Row(g1, spacing=4, wrap=True),
                            ft.Row(g2, spacing=4, wrap=True),
                            ft.FilledButton(
                                "ਗੁਨੀਆ ਚੈੱਕ ਕਰੋ",
                                style=btn_style(ft.colors.INDIGO_700),
                                on_click=lambda _: (
                                    (
                                        lambda v1, v2: (
                                            setattr(gunya_res_label, "value", f"ਗੁਨੀਆ: {pk(math.sqrt(v1**2 + v2**2))}"),
                                            update_history(0, "Tool: Diagonal", f"{pk(v1)} & {pk(v2)}", False),
                                            page.update(),
                                        )
                                    )(to_karm(*[f.value for f in g1]), to_karm(*[f.value for f in g2])),
                                ),
                            ),
                            gunya_res_label,
                            ft.Divider(),
                            ft.Text("ਗੁੰਮ ਬਾਹੀ (Target Area):", weight="bold", size=12),
                            ft.Row(sf_total, spacing=4, wrap=True),
                            ft.Row(sf_b1, spacing=4, wrap=True),
                            ft.Row(sf_b2, spacing=4, wrap=True),
                            sf_b2_res,
                            ft.Row(sf_b3, spacing=4, wrap=True),
                            sf_b3_res,
                            ft.FilledButton("ਬਾਹੀ ਲੱਭੋ", on_click=find_missing_side, style=btn_style(ft.colors.ORANGE_800)),
                            sf_b4_res,
                        ],
                        spacing=8,
                    ),
                )
            ],
        ),
        ft.ExpansionTile(
            title=ft.Text("🔄 ਇਕਾਈ ਕਨਵਰਟਰ", weight="bold", size=14, color="blue"),
            controls=[
                ft.Container(
                    padding=10,
                    content=ft.Column(
                        [
                            ft.Row([conv_input, conv_dropdown], spacing=6, wrap=True),
                            ft.FilledButton("ਬਦਲੋ", on_click=convert_units, style=btn_style(ft.colors.BLUE_700)),
                            conv_res,
                        ],
                        spacing=8,
                    ),
                )
            ],
        ),
        ft.Container(
            padding=10,
            margin=ft.margin.only(top=8),
            bgcolor=ft.colors.WHITE,
            border_radius=10,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text("📋 ਹਿਸਟਰੀ", size=15, weight="bold"),
                            ft.IconButton(ft.icons.DELETE_SWEEP, icon_color="red", on_click=clear_all_history),
                        ],
                        alignment="spaceBetween",
                    ),
                    calculation_history,
                ],
                spacing=6,
            ),
        ),
    )


if __name__ == "__main__":
    ft.app(main)