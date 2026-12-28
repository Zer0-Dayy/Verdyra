"""Bluetooth discovery and demo controls."""

import flet as ft

import Theme


class ConnectionPage:
    name = "Connection"

    def __init__(self, app):
        self.app = app
        self.targets = []
        self.scanning = False
        self.busy = False
        self.feedback = ""
        self.links = ft.Column(spacing=8)
        self.results = ft.Column(spacing=8)
        self.scan_button = ft.FilledButton("Scan for controllers", icon=ft.Icons.BLUETOOTH_SEARCHING_ROUNDED,
                                           on_click=lambda e: self.app.run(self._scan))
        self.scan_ring = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
        self.actions = ft.Row(spacing=8, wrap=True)
        self.root = None

    def build(self) -> ft.Control:
        s = self.app.session
        if s.demo:
            help_text = "Scan to find the simulated controller. Exit demo to use Bluetooth."
        elif self.app.android:
            help_text = ("Turn on Bluetooth and keep the screen on. Android 7–11 also needs Location. "
                         "On Android 12 or later, allow Nearby devices.")
        else:
            help_text = ("Power the ESP and keep it nearby. Disconnect any other client. "
                         "No pairing or passkey is needed.")
        self.finder = Theme.card([
            Theme.title("Find a controller", 17),
            Theme.caption(help_text, 13),
            ft.Row([self.scan_button, self.scan_ring], spacing=10, wrap=True),
            self.results,
        ])
        sections = [
            Theme.title("Connection"),
            Theme.card([self.links, self.actions]),
            self.finder,
        ]
        if s.demo:
            c = s.demo_controller

            def toggle(label, value, setter):
                return ft.Row([ft.Text(label, expand=True, size=14),
                               ft.Switch(value=value, tooltip=label,
                                         on_change=lambda e: setter(bool(e.control.value)))])

            sections.append(Theme.card([
                Theme.title("Demo controls", 17),
                toggle("Controller in range", c.ble_in_range, c.set_ble_in_range),
                toggle("External 5 V power", c.external_power, c.set_external_power),
                toggle("Wi-Fi outage", c.wifi_outage, c.set_wifi_outage),
                toggle("Overheating (alarm 0)", c.heat, c.set_heat),
            ]))
        self.root = ft.Column(sections, spacing=16)
        self.refresh("all")
        return self.root

    def needs_rebuild(self) -> bool:
        return False

    def refresh(self, kind: str) -> list:
        if self.root is None or kind not in ("all", "link"):
            return []
        s = self.app.session
        if s.ble.connected:
            text, color = f"Connected to {s.ble_target.label if s.ble_target else 'controller'}", Theme.GOOD
        elif s.ble_reconnecting:
            text, color = "Reconnecting…", Theme.WARN
        else:
            text, color = "Not connected", Theme.NEUTRAL
        self.links.controls = [
            ft.Row([ft.Icon(ft.Icons.BLUETOOTH_ROUNDED, color=color),
                    ft.Text(text, weight=ft.FontWeight.W_600, expand=True)],
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ]
        actions = []
        if s.connected or s.ble_reconnecting:
            actions.append(ft.OutlinedButton("Disconnect", icon=ft.Icons.LINK_OFF_ROUNDED,
                                             on_click=lambda e: self.app.run(self._disconnect)))
        else:
            actions.append(ft.OutlinedButton("Exit demo" if s.demo else "Try demo",
                                             disabled=self.busy or self.scanning,
                                             on_click=self.app.switch_mode))
        self.actions.controls = actions
        self.finder.visible = not (s.connected or s.ble_reconnecting)
        self.scan_button.disabled = self.scanning or self.busy or s.connected or s.ble_reconnecting
        self.scan_ring.visible = self.scanning
        if s.connected:
            self.feedback = ""
            self.targets = []
        self._paint_results()
        return [self.root]

    def _paint_results(self) -> None:
        rows = []
        disabled = self.busy or self.scanning or self.app.session.connected or self.app.session.ble_reconnecting
        if self.feedback:
            rows.append(Theme.banner(self.feedback))
        for target in self.targets:
            detail = target.address
            if target.rssi is not None:
                detail += f" · {target.rssi} dBm"
            info = [ft.Text(target.label, weight=ft.FontWeight.W_600), Theme.caption(detail)]
            if target.name_only:
                info.append(Theme.caption("Name match only. Connect to check the service."))
            connect = ft.FilledButton("Connect", disabled=disabled,
                                      on_click=lambda e, t=target: self.app.run(self._connect, t))
            if self.app.compact:
                content = ft.Column([*info, connect], spacing=6)
            else:
                content = ft.Row([ft.Icon(ft.Icons.BLUETOOTH_ROUNDED, color=ft.Colors.PRIMARY),
                                  ft.Column(info, spacing=2, expand=True), connect])
            rows.append(ft.Container(content=content, bgcolor=Theme.tint(Theme.NEUTRAL, 0.06),
                                     border_radius=12, padding=12))
        self.results.controls = rows
        self.results.visible = bool(rows)

    async def _scan(self) -> None:
        if self.scanning or self.busy or self.app.session.connected or self.app.session.ble_reconnecting:
            return
        self.scanning = True
        self.targets = []
        self.feedback = ""
        self.app.refresh_page()
        try:
            self.targets = await self.app.session.scan()
            if not self.targets:
                if self.app.session.demo:
                    self.feedback = "Turn on Controller in range below, then scan again."
                else:
                    prefix = "Other BLE devices were detected. " if self.app.android else ""
                    self.feedback = (prefix + "No Verdyra controller found. Check that the ESP is running "
                                     "the full firmware and disconnect any other client.")
        except Exception as error:
            self.feedback = str(error)
        finally:
            self.scanning = False
            self.app.refresh_page()

    async def _connect(self, target) -> None:
        if self.busy or self.scanning or self.app.session.connected or self.app.session.ble_reconnecting:
            return
        self.feedback = ""
        self.busy = True
        self.app.refresh_page()
        try:
            await self.app.session.connect_ble(target)
            if self.app.session.connected:
                self.app.notice(f"Connected to {target.label} over Bluetooth.")
                self.app.navigate("Dashboard")
        except Exception as error:
            self.feedback = self.app.explain(error, "Connection failed")
        finally:
            self.busy = False
            self.app.refresh_page()

    async def _disconnect(self) -> None:
        await self.app.session.disconnect()
        self.app.notice("Disconnected.")
