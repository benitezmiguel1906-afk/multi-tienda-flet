"""Multi Tienda: gestión comercial accesible para Android con Flet."""
from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

import flet as ft

APP_TITLE = "Multi Tienda"
DATA_FILE = "datos_tienda.json"
SECTIONS = [
    "Inicio", "Ajustes", "Productos y catálogo", "Compras", "Nueva venta",
    "Historial de ventas", "Gastos", "Clientes y puntos", "Promociones", "Informe general",
]
UNITS = ["ud", "kg", "lt", "pza", "docena"]
PAYMENTS = ["Efectivo", "Transferencia", "A crédito"]
PRICE_LISTS = ["Minorista", "Mayorista"]


def data_path() -> Path:
    """Prefer Flet's app-private storage; use the current directory as a fallback."""
    storage = os.environ.get("FLET_APP_STORAGE_DATA", "").strip()
    if storage:
        folder = Path(storage).expanduser()
    else:
        folder = Path.cwd()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        return folder / DATA_FILE
    except OSError:
        fallback = Path.cwd() / DATA_FILE
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback


def empty_data() -> dict[str, Any]:
    return {
        "settings": {
            "business_name": "Mi negocio", "phone": "", "country_code": "595",
            "point_rate": 100000, "primary_color": "#1565C0", "printer_size": "80mm",
        },
        "products": [], "customers": [], "sales": [], "expenses": [], "promotions": [],
        "next_sale_number": 1,
    }


def load_data() -> dict[str, Any]:
    path = data_path()
    try:
        with path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)
        if not isinstance(loaded, dict):
            return empty_data()
        base = empty_data()
        for key in ("products", "customers", "sales", "expenses", "promotions"):
            if isinstance(loaded.get(key), list):
                base[key] = loaded[key]
        if isinstance(loaded.get("settings"), dict):
            base["settings"].update(loaded["settings"])
        base["next_sale_number"] = max(1, int(loaded.get("next_sale_number", 1)))
        return base
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return empty_data()


def save_data(data: dict[str, Any]) -> None:
    path = data_path()
    temporary = path.with_suffix(".json.tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


def money(value: Any) -> str:
    try:
        amount = int(round(float(value)))
    except (TypeError, ValueError):
        amount = 0
    return f"{amount:,}".replace(",", ".") + " Gs"


def number(value: Any, default: float = 0) -> float:
    try:
        text = str(value).strip().replace(".", "").replace(",", ".")
        return float(text) if text else default
    except (TypeError, ValueError):
        return default


def today() -> str:
    return date.today().isoformat()


def now_text() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def make_id(prefix: str) -> str:
    return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"


def main(page: ft.Page) -> None:
    data = load_data()
    page.title = APP_TITLE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    page.spacing = 12
    page.scroll = ft.ScrollMode.AUTO
    page.theme = ft.Theme(color_scheme_seed=data["settings"].get("primary_color", "#1565C0"))
    page.on_error = lambda event: notify(f"Ocurrió un error: {event.data}", error=True)
    selected_section = "Inicio"
    cart: dict[str, int] = {}

    def notify(message: str, error: bool = False) -> None:
        page.open(ft.SnackBar(content=ft.Text(message), duration=4500))

    def persist(message: str = "Cambios guardados.") -> None:
        try:
            save_data(data)
            notify(message)
        except OSError as exc:
            notify(f"No se pudieron guardar los datos: {exc}", error=True)

    def heading(text: str, subtitle: str | None = None) -> list[ft.Control]:
        controls: list[ft.Control] = [ft.Text(text, size=25, weight=ft.FontWeight.BOLD)]
        if subtitle:
            controls.append(ft.Text(subtitle, size=15))
        return controls

    def input_field(label: str, value: str = "", hint: str = "", multiline: bool = False) -> ft.TextField:
        return ft.TextField(
            label=label, tooltip=label, value=value, hint_text=hint,
            multiline=multiline, min_lines=3 if multiline else 1,
            max_lines=5 if multiline else 1, text_size=16,
        )

    def dropdown(label: str, options: list[str], value: str | None = None) -> ft.Dropdown:
        return ft.Dropdown(
            label=label, tooltip=label, value=value or options[0],
            options=[ft.dropdown.Option(item) for item in options], text_size=16,
        )

    def button(label: str, handler: Any, icon: str | None = None) -> ft.Control:
        return ft.ElevatedButton(
            text=label, tooltip=label, icon=icon, on_click=handler,
            height=52, style=ft.ButtonStyle(padding=ft.padding.symmetric(horizontal=18, vertical=12)),
        )

    def section_card(title: str, body: str) -> ft.Control:
        return ft.Card(content=ft.Container(
            content=ft.Column([ft.Text(title, weight=ft.FontWeight.BOLD, size=17), ft.Text(body, size=15)], spacing=8),
            padding=16,
        ))

    def persist_and_refresh(message: str) -> None:
        try:
            save_data(data)
            notify(message)
            render()
        except OSError as exc:
            notify(f"No se pudieron guardar los datos: {exc}", error=True)

    def sorted_products() -> list[dict[str, Any]]:
        return sorted(data["products"], key=lambda item: str(item.get("name", "")).casefold())

    def find_product(product_id: str) -> dict[str, Any] | None:
        return next((p for p in data["products"] if p.get("id") == product_id), None)

    def render_home() -> list[ft.Control]:
        settings = data["settings"]
        sales_today = [s for s in data["sales"] if str(s.get("date", ""))[:10] == today()]
        total_today = sum(number(s.get("total")) for s in sales_today)
        alerts = [p for p in sorted_products() if number(p.get("stock")) <= number(p.get("min_stock"))]
        points = sorted(data["customers"], key=lambda c: number(c.get("points")), reverse=True)[:5]
        controls = heading(str(settings.get("business_name", "Mi negocio")), f"Teléfono: {settings.get('phone') or 'No configurado'}")
        controls.extend([
            section_card("Ventas de hoy", f"{len(sales_today)} ventas · {money(total_today)}"),
            section_card("Clientes", str(len(data["customers"]))),
            section_card("Promociones activas", str(len(data["promotions"]))),
            ft.Text("Accesos rápidos", size=20, weight=ft.FontWeight.BOLD),
        ])
        quick = ["Nueva venta", "Productos y catálogo", "Compras", "Clientes y puntos", "Gastos", "Informe general"]
        controls.extend(button(name, lambda e, target=name: show_section(target), icon=ft.Icons.ARROW_FORWARD) for name in quick)
        controls.append(ft.Text("Alertas de stock bajo", size=20, weight=ft.FontWeight.BOLD))
        if alerts:
            controls.extend(section_card(
                str(p.get("name", "Producto")),
                f"Stock: {p.get('stock', 0)} {p.get('unit', 'ud')} · mínimo: {p.get('min_stock', 0)}",
            ) for p in alerts)
        else:
            controls.append(ft.Text("No hay productos por debajo del stock mínimo."))
        controls.append(ft.Text("Clientes con más puntos", size=20, weight=ft.FontWeight.BOLD))
        if points:
            controls.extend(section_card(str(c.get("name", "Cliente")), f"{int(number(c.get('points')))} puntos") for c in points)
        else:
            controls.append(ft.Text("Todavía no hay clientes registrados."))
        return controls

    def render_settings() -> list[ft.Control]:
        settings = data["settings"]
        name = input_field("Nombre del negocio", str(settings.get("business_name", "")))
        phone = input_field("Teléfono del negocio", str(settings.get("phone", "")))
        country = input_field("Código de país sin +", str(settings.get("country_code", "595")))
        point_rate = input_field("Guaraníes por punto de fidelidad", str(settings.get("point_rate", 100000)))
        color = input_field("Color principal (nombre o código hexadecimal)", str(settings.get("primary_color", "#1565C0")))
        printer = dropdown("Tamaño de impresora térmica", ["58mm", "80mm"], str(settings.get("printer_size", "80mm")))

        def save_settings(_: Any) -> None:
            if not name.value.strip():
                notify("Escribí el nombre del negocio.", error=True)
                return
            if number(point_rate.value) <= 0:
                notify("La equivalencia de puntos debe ser mayor que cero.", error=True)
                return
            settings.update({
                "business_name": name.value.strip(), "phone": phone.value.strip(),
                "country_code": country.value.strip() or "595", "point_rate": int(number(point_rate.value, 100000)),
                "primary_color": color.value.strip() or "#1565C0", "printer_size": printer.value or "80mm",
            })
            try:
                save_data(data)
                page.theme = ft.Theme(color_scheme_seed=settings["primary_color"])
                notify("Ajustes guardados.")
                render()
            except (OSError, ValueError) as exc:
                notify(f"No se pudieron guardar los ajustes: {exc}", error=True)

        return heading("Ajustes") + [name, phone, country, point_rate, color, printer, button("Guardar ajustes", save_settings, ft.Icons.SAVE)]

    def render_products() -> list[ft.Control]:
        search = input_field("Buscar producto por nombre o código")
        name = input_field("Nombre del producto")
        description = input_field("Descripción", multiline=True)
        retail = input_field("Precio minorista en Gs")
        wholesale = input_field("Precio mayorista en Gs")
        cost = input_field("Costo unitario en Gs")
        code = input_field("Código de barras o QR")
        unit = dropdown("Unidad de medida", UNITS)
        stock = input_field("Stock actual")
        minimum = input_field("Stock mínimo para alerta")
        catalog = ft.Checkbox(label="Mostrar en catálogo", value=True, tooltip="Mostrar este producto en el catálogo para compartir")
        listing = ft.Column(spacing=8)

        def refresh_list(_: Any = None) -> None:
            query = (search.value or "").strip().casefold()
            matches = [p for p in sorted_products() if query in str(p.get("name", "")).casefold() or query in str(p.get("code", "")).casefold()]
            listing.controls = []
            for product in matches:
                text = (f"{product.get('description', '')}\n" if product.get("description") else "") + (
                    f"Minorista: {money(product.get('retail'))} · Mayorista: {money(product.get('wholesale'))}\n"
                    f"Costo: {money(product.get('cost'))} · Código: {product.get('code') or 'Sin código'}\n"
                    f"Stock: {product.get('stock', 0)} {product.get('unit', 'ud')} · Mínimo: {product.get('min_stock', 0)}"
                )
                delete_button = button(f"Eliminar {product.get('name', 'producto')}", lambda e, pid=product["id"]: delete_product(pid), ft.Icons.DELETE)
                listing.controls.append(section_card(str(product.get("name", "Producto")), text))
                listing.controls.append(delete_button)
            if not matches:
                listing.controls.append(ft.Text("No se encontraron productos."))
            page.update()

        search.on_change = refresh_list

        def add_product(_: Any) -> None:
            if not name.value.strip():
                notify("El nombre del producto es obligatorio.", error=True)
                return
            item = {
                "id": make_id("prod"), "name": name.value.strip(), "description": (description.value or "").strip(),
                "retail": int(number(retail.value)), "wholesale": int(number(wholesale.value)),
                "cost": int(number(cost.value)), "code": (code.value or "").strip(),
                "unit": unit.value or "ud", "stock": number(stock.value), "min_stock": number(minimum.value),
                "show_catalog": bool(catalog.value),
            }
            data["products"].append(item)
            persist_and_refresh("Producto agregado.")

        def copy_catalog(_: Any) -> None:
            items = [p for p in sorted_products() if p.get("show_catalog")]
            if not items:
                notify("No hay productos marcados para el catálogo.", error=True)
                return
            lines = [str(data["settings"].get("business_name", "Mi negocio")), "Catálogo de productos", ""]
            for product in items:
                lines.append(f"{product.get('name')} — {money(product.get('retail'))} por {product.get('unit', 'ud')}")
                if product.get("description"):
                    lines.append(str(product["description"]))
            lines.extend(["", f"Consultas: {data['settings'].get('phone') or 'contactanos'}"])
            page.set_clipboard("\n".join(lines))
            notify("Catálogo completo copiado. Ya podés pegarlo en WhatsApp para compartirlo.")

        refresh_list()
        return heading("Productos y catálogo", "Agregá productos y prepará un texto de catálogo para copiar y compartir.") + [
            search, name, description, retail, wholesale, cost, code, unit, stock, minimum, catalog,
            button("Agregar producto", add_product, ft.Icons.ADD),
            button("Copiar texto del catálogo", copy_catalog, ft.Icons.SHARE),
            ft.Text("Productos registrados", size=20, weight=ft.FontWeight.BOLD), listing,
        ]

    def delete_product(product_id: str) -> None:
        product = find_product(product_id)
        if product is None:
            notify("El producto ya no existe.", error=True)
            return
        data["products"] = [p for p in data["products"] if p.get("id") != product_id]
        persist_and_refresh("Producto eliminado.")

    def render_purchases() -> list[ft.Control]:
        products = sorted_products()
        if not products:
            return heading("Compras") + [ft.Text("Primero agregá productos en Productos y catálogo.")]
        chooser = ft.Dropdown(label="Producto comprado", tooltip="Elegí el producto que ingresó al stock", options=[
            ft.dropdown.Option(key=p["id"], text=f"{p.get('name')} · stock {p.get('stock', 0)}") for p in products
        ])
        quantity = input_field("Cantidad comprada")
        unit_cost = input_field("Nuevo costo unitario en Gs")
        concept = input_field("Concepto del gasto", "Compra de mercadería")

        def register(_: Any) -> None:
            product = find_product(chooser.value or "")
            qty, cost_value = number(quantity.value), number(unit_cost.value)
            if product is None or qty <= 0:
                notify("Elegí un producto y una cantidad mayor que cero.", error=True)
                return
            if cost_value < 0:
                notify("El costo no puede ser negativo.", error=True)
                return
            product["stock"] = number(product.get("stock")) + qty
            product["cost"] = int(cost_value)
            data["expenses"].append({
                "id": make_id("expense"), "concept": (concept.value or "Compra de mercadería").strip(),
                "amount": int(round(qty * cost_value)), "date": now_text(), "source": "compra",
                "product": product.get("name"), "quantity": qty,
            })
            persist_and_refresh("Compra registrada: se actualizó el stock, el costo y los gastos.")

        return heading("Compras") + [chooser, quantity, unit_cost, concept, button("Registrar compra y gasto", register, ft.Icons.SHOPPING_BAG)]

    def customer_options() -> list[ft.dropdown.Option]:
        return [ft.dropdown.Option(key="", text="Sin cliente")] + [
            ft.dropdown.Option(key=str(c.get("id")), text=str(c.get("name", "Cliente"))) for c in data["customers"]
        ]

    def render_sale() -> list[ft.Control]:
        cart.clear()
        customer = ft.Dropdown(label="Cliente (opcional)", tooltip="Elegí cliente para acumular puntos", options=customer_options(), value="")
        price_list = dropdown("Lista de precios", PRICE_LISTS, "Minorista")
        payment = dropdown("Método de pago", PAYMENTS, "Efectivo")
        search = input_field("Buscar producto para agregar al carrito")
        product_results = ft.Column(spacing=6)
        cart_view = ft.Column(spacing=8)
        total_text = ft.Text("Total: 0 Gs", size=22, weight=ft.FontWeight.BOLD)
        points_text = ft.Text("Puntos a otorgar: 0", size=17)
        search.on_change = lambda e: refresh_products()

        def total_amount() -> int:
            amount = 0
            for product_id, qty in cart.items():
                product = find_product(product_id)
                if product:
                    price_key = "wholesale" if price_list.value == "Mayorista" else "retail"
                    amount += int(round(number(product.get(price_key)) * qty))
            return amount

        def refresh_cart() -> None:
            cart_view.controls = []
            for product_id, qty in list(cart.items()):
                product = find_product(product_id)
                if not product:
                    continue
                price_key = "wholesale" if price_list.value == "Mayorista" else "retail"
                price = number(product.get(price_key))
                cart_view.controls.append(section_card(
                    str(product.get("name")), f"Cantidad: {qty:g} {product.get('unit', 'ud')} · {money(price)} c/u · {money(price * qty)}",
                ))
                cart_view.controls.append(ft.Row([
                    button(f"Quitar una unidad de {product.get('name')}", lambda e, pid=product_id: adjust(pid, -1), ft.Icons.REMOVE),
                    button(f"Agregar una unidad de {product.get('name')}", lambda e, pid=product_id: adjust(pid, 1), ft.Icons.ADD),
                ], wrap=True, spacing=12))
            total = total_amount()
            points = int(total // max(1, number(data["settings"].get("point_rate"), 100000))) if customer.value else 0
            total_text.value = f"Total: {money(total)}"
            points_text.value = f"Puntos a otorgar: {points}"
            page.update()

        def adjust(product_id: str, delta: int) -> None:
            product = find_product(product_id)
            if product is None:
                return
            new_qty = cart.get(product_id, 0) + delta
            if new_qty < 0:
                return
            if new_qty > number(product.get("stock")):
                notify(f"Stock insuficiente de {product.get('name')}. Disponible: {product.get('stock', 0)}.", error=True)
                return
            if new_qty == 0:
                cart.pop(product_id, None)
            else:
                cart[product_id] = new_qty
            refresh_cart()

        def refresh_products() -> None:
            query = (search.value or "").strip().casefold()
            results = [p for p in sorted_products() if query in str(p.get("name", "")).casefold() or query in str(p.get("code", "")).casefold()]
            product_results.controls = []
            for product in results[:30]:
                price_key = "wholesale" if price_list.value == "Mayorista" else "retail"
                text = f"{money(product.get(price_key))} · disponible {product.get('stock', 0)} {product.get('unit', 'ud')}"
                product_results.controls.extend([
                    section_card(str(product.get("name")), text),
                    button(f"Agregar {product.get('name')} al carrito", lambda e, pid=product["id"]: adjust(pid, 1), ft.Icons.ADD_SHOPPING_CART),
                ])
            if not results:
                product_results.controls.append(ft.Text("No hay productos que coincidan."))
            page.update()

        price_list.on_change = lambda e: refresh_cart()
        customer.on_change = lambda e: refresh_cart()

        def confirm_sale(_: Any) -> None:
            if not cart:
                notify("Agregá por lo menos un producto al carrito.", error=True)
                return
            lines = []
            cost_total = 0
            for product_id, qty in cart.items():
                product = find_product(product_id)
                if not product or qty > number(product.get("stock")):
                    notify("El stock cambió. Revisá el carrito antes de confirmar.", error=True)
                    return
                price_key = "wholesale" if price_list.value == "Mayorista" else "retail"
                unit_price = int(number(product.get(price_key)))
                line_total = int(round(unit_price * qty))
                lines.append({"product_id": product_id, "name": product.get("name"), "quantity": qty,
                              "unit": product.get("unit", "ud"), "unit_price": unit_price, "subtotal": line_total})
                product["stock"] = number(product.get("stock")) - qty
                cost_total += int(round(number(product.get("cost")) * qty))
            total = total_amount()
            points = int(total // max(1, number(data["settings"].get("point_rate"), 100000))) if customer.value else 0
            client = next((c for c in data["customers"] if str(c.get("id")) == str(customer.value)), None)
            if payment.value == "A crédito" and client is None:
                notify("Para registrar una venta a crédito, elegí un cliente.", error=True)
                # Undo temporary stock changes before leaving.
                for line in lines:
                    product = find_product(line["product_id"])
                    if product:
                        product["stock"] = number(product.get("stock")) + number(line["quantity"])
                return
            if client:
                client["points"] = int(number(client.get("points")) + points)
            sale_number = int(data.get("next_sale_number", 1))
            sale = {
                "id": make_id("sale"), "number": sale_number, "date": now_text(),
                "customer_id": client.get("id") if client else None,
                "customer": client.get("name", "Venta sin cliente") if client else "Venta sin cliente",
                "payment": payment.value or "Efectivo", "price_list": price_list.value or "Minorista",
                "items": lines, "total": total, "cost": cost_total, "points": points,
            }
            data["sales"].append(sale)
            data["next_sale_number"] = sale_number + 1
            try:
                save_data(data)
            except OSError as exc:
                # Revert in-memory changes if persistence failed.
                data["sales"].remove(sale)
                data["next_sale_number"] = sale_number
                if client:
                    client["points"] = int(number(client.get("points")) - points)
                for line in lines:
                    product = find_product(line["product_id"])
                    if product:
                        product["stock"] = number(product.get("stock")) + number(line["quantity"])
                notify(f"No se pudo guardar la venta: {exc}", error=True)
                return
            ticket_lines = [f"{data['settings'].get('business_name', 'Mi negocio')}", f"Venta número {sale_number}", f"Fecha: {sale['date']}", f"Cliente: {sale['customer']}", f"Pago: {sale['payment']}", ""]
            ticket_lines.extend(f"{line['name']} x {line['quantity']:g} — {money(line['subtotal'])}" for line in lines)
            ticket_lines.extend(["", f"TOTAL: {money(total)}", f"Puntos otorgados: {points}"])
            cart.clear()
            page.open(ft.AlertDialog(
                modal=True, title=ft.Text("Venta confirmada"),
                content=ft.Column([ft.Text("Ticket de venta"), ft.Text("\n".join(ticket_lines), selectable=True)], tight=True, scroll=ft.ScrollMode.AUTO),
                actions=[ft.TextButton("Cerrar", tooltip="Cerrar el ticket", on_click=lambda e: (page.close(e.control.page.overlay[-1]), render()))],
            ))
            render()

        refresh_products()
        refresh_cart()
        return heading("Nueva venta", "Buscá productos, agregalos con botones amplios y revisá el total antes de confirmar.") + [
            customer, price_list, payment, search, product_results,
            ft.Text("Carrito", size=21, weight=ft.FontWeight.BOLD), cart_view, total_text, points_text,
            button("Confirmar venta", confirm_sale, ft.Icons.POINT_OF_SALE),
        ]

    def render_sales_history() -> list[ft.Control]:
        controls = heading("Historial de ventas", "Las ventas más recientes aparecen primero.")
        for sale in sorted(data["sales"], key=lambda s: str(s.get("date", "")), reverse=True):
            controls.append(section_card(
                f"Venta número {sale.get('number', '—')} · {money(sale.get('total'))}",
                f"Fecha: {sale.get('date', '')}\nCliente: {sale.get('customer', 'Venta sin cliente')}\n"
                f"Pago: {sale.get('payment', '')} · Puntos: {sale.get('points', 0)}",
            ))
        if not data["sales"]:
            controls.append(ft.Text("Todavía no se registraron ventas."))
        return controls

    def render_expenses() -> list[ft.Control]:
        concept = input_field("Concepto del gasto")
        amount = input_field("Monto del gasto en Gs")
        date_field = input_field("Fecha del gasto (AAAA-MM-DD)", today())

        def add_expense(_: Any) -> None:
            value = number(amount.value)
            if not concept.value.strip() or value <= 0:
                notify("Ingresá un concepto y un monto mayor que cero.", error=True)
                return
            if not valid_date(date_field.value or ""):
                notify("La fecha debe tener el formato AAAA-MM-DD.", error=True)
                return
            data["expenses"].append({"id": make_id("expense"), "concept": concept.value.strip(), "amount": int(value), "date": date_field.value, "source": "manual"})
            persist_and_refresh("Gasto registrado.")

        controls = heading("Gastos") + [concept, amount, date_field, button("Registrar gasto", add_expense, ft.Icons.RECEIPT_LONG), ft.Text("Gastos registrados", size=20, weight=ft.FontWeight.BOLD)]
        for expense in sorted(data["expenses"], key=lambda item: str(item.get("date", "")), reverse=True):
            details = f"Fecha: {expense.get('date', '')} · Monto: {money(expense.get('amount'))}"
            if expense.get("product"):
                details += f"\nProducto: {expense['product']} · Cantidad: {expense.get('quantity', '')}"
            controls.append(section_card(str(expense.get("concept", "Gasto")), details))
        if not data["expenses"]:
            controls.append(ft.Text("Todavía no hay gastos registrados."))
        return controls

    def render_customers() -> list[ft.Control]:
        name = input_field("Nombre del cliente")
        phone = input_field("Teléfono del cliente")
        search = input_field("Buscar cliente por nombre o teléfono")
        listing = ft.Column(spacing=8)

        def refresh(_: Any = None) -> None:
            query = (search.value or "").casefold().strip()
            matches = [c for c in sorted(data["customers"], key=lambda x: str(x.get("name", "")).casefold()) if query in str(c.get("name", "")).casefold() or query in str(c.get("phone", "")).casefold()]
            listing.controls = [section_card(str(c.get("name", "Cliente")), f"Teléfono: {c.get('phone') or 'No registrado'}\nPuntos acumulados: {int(number(c.get('points')))}") for c in matches]
            if not matches:
                listing.controls.append(ft.Text("No se encontraron clientes."))
            page.update()

        search.on_change = refresh

        def add_customer(_: Any) -> None:
            if not name.value.strip():
                notify("El nombre del cliente es obligatorio.", error=True)
                return
            data["customers"].append({"id": make_id("client"), "name": name.value.strip(), "phone": (phone.value or "").strip(), "points": 0})
            persist_and_refresh("Cliente registrado.")

        refresh()
        return heading("Clientes y puntos") + [name, phone, button("Agregar cliente", add_customer, ft.Icons.PERSON_ADD), search, listing]

    def render_promotions() -> list[ft.Control]:
        title = input_field("Título de la promoción")
        description = input_field("Descripción de la oferta", multiline=True)
        price = input_field("Precio promocional en Gs")

        def add_promotion(_: Any) -> None:
            if not title.value.strip() or number(price.value) <= 0:
                notify("Ingresá un título y un precio promocional mayor que cero.", error=True)
                return
            data["promotions"].append({"id": make_id("promo"), "title": title.value.strip(), "description": (description.value or "").strip(), "price": int(number(price.value)), "date": now_text()})
            persist_and_refresh("Promoción creada.")

        controls = heading("Promociones") + [title, description, price, button("Crear promoción", add_promotion, ft.Icons.LOCAL_OFFER), ft.Text("Promociones registradas", size=20, weight=ft.FontWeight.BOLD)]
        for promotion in reversed(data["promotions"]):
            controls.append(section_card(str(promotion.get("title", "Promoción")), f"{promotion.get('description', '')}\nPrecio promocional: {money(promotion.get('price'))}"))
        if not data["promotions"]:
            controls.append(ft.Text("Todavía no hay promociones."))
        return controls

    def valid_date(value: str) -> bool:
        try:
            date.fromisoformat(value.strip())
            return len(value.strip()) == 10
        except ValueError:
            return False

    def render_report() -> list[ft.Control]:
        start = input_field("Desde (AAAA-MM-DD)", today())
        end = input_field("Hasta (AAAA-MM-DD)", today())
        result = ft.Column(spacing=8)

        def calculate(_: Any = None) -> None:
            if not valid_date(start.value or "") or not valid_date(end.value or ""):
                notify("Ingresá ambas fechas en formato AAAA-MM-DD.", error=True)
                return
            first, last = start.value.strip(), end.value.strip()
            if first > last:
                notify("La fecha Desde no puede ser posterior a Hasta.", error=True)
                return
            sales = [s for s in data["sales"] if first <= str(s.get("date", ""))[:10] <= last]
            expenses = [x for x in data["expenses"] if first <= str(x.get("date", ""))[:10] <= last]
            total = sum(number(s.get("total")) for s in sales)
            cost_total = sum(number(s.get("cost")) for s in sales)
            # Compras se registran como desembolso, pero no se restan dos veces:
            # el costo de los productos vendidos ya refleja el costo de mercadería.
            operational_expenses = sum(number(x.get("amount")) for x in expenses if x.get("source") != "compra")
            purchase_outlays = sum(number(x.get("amount")) for x in expenses if x.get("source") == "compra")
            gross = total - cost_total
            net = gross - operational_expenses
            result.controls = [
                section_card("Período", f"{first} a {last}"),
                section_card("Cantidad de ventas", str(len(sales))),
                section_card("Total vendido", money(total)),
                section_card("Costo de lo vendido", money(cost_total)),
                section_card("Ganancia bruta", money(gross)),
                section_card("Total de gastos operativos", money(operational_expenses)),
                section_card("Desembolsos por compras (informativo)", money(purchase_outlays)),
                section_card("Ganancia neta", money(net)),
            ]
            page.update()

        return heading("Informe general", "Las compras figuran en Gastos como desembolsos, pero no se vuelven a restar en la ganancia neta porque el costo vendido ya las contempla.") + [start, end, button("Calcular informe", calculate, ft.Icons.ANALYTICS), result]

    renderers: dict[str, Any] = {
        "Inicio": render_home, "Ajustes": render_settings, "Productos y catálogo": render_products,
        "Compras": render_purchases, "Nueva venta": render_sale,
        "Historial de ventas": render_sales_history, "Gastos": render_expenses,
        "Clientes y puntos": render_customers, "Promociones": render_promotions,
        "Informe general": render_report,
    }

    def show_section(section: str) -> None:
        nonlocal selected_section
        selected_section = section if section in renderers else "Inicio"
        render()

    def render() -> None:
        page.clean()
        page.add(ft.Text(APP_TITLE, size=26, weight=ft.FontWeight.BOLD))
        page.add(ft.Text(f"Sección: {selected_section}", size=16))
        page.add(ft.Column([
            ft.Text("Secciones", size=18, weight=ft.FontWeight.BOLD),
            *[button(section, lambda e, target=section: show_section(target)) for section in SECTIONS],
        ], spacing=8))
        page.add(ft.Divider())
        page.add(ft.Column(renderers[selected_section](), spacing=12, expand=True, scroll=ft.ScrollMode.AUTO))
        page.update()

    render()


if __name__ == "__main__":
    ft.app(target=main)
