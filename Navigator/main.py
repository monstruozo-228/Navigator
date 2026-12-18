from __future__ import annotations

import json
import math
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scatter import Scatter
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, Rectangle

from navigation import NavigationGraph

BASE = Path(__file__).resolve().parent


class FloorMap(Widget):
    """Map image and route are drawn in the same coordinate system."""
    def __init__(self, image_path: Path, map_width: int, map_height: int, **kwargs):
        super().__init__(**kwargs)
        self.map_width = map_width
        self.map_height = map_height
        self.route_points = []
        self.route_color = (0.0, 0.72, 0.25, 1.0)
        self.start_color = (0.10, 0.42, 0.95, 1.0)
        self.finish_color = (0.95, 0.30, 0.12, 1.0)
        texture = CoreImage(str(image_path)).texture
        with self.canvas.before:
            self.bg = Rectangle(texture=texture, pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)
        self.redraw_route()

    def _sync_bg(self, *_):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def set_route(self, points):
        self.route_points = list(points or [])
        self.redraw_route()

    def redraw_route(self):
        self.canvas.after.clear()
        if not self.route_points:
            return
        pts = []
        for x, y_top in self.route_points:
            pts.extend((float(x), self.map_height - float(y_top)))
        with self.canvas.after:
            if len(pts) >= 4:
                Color(*self.route_color)
                Line(points=pts, width=dp(4), cap='round', joint='round')
            sx, sy = pts[0], pts[1]
            ex, ey = pts[-2], pts[-1]
            Color(*self.start_color)
            Ellipse(pos=(sx-dp(7), sy-dp(7)), size=(dp(14), dp(14)))
            Color(*self.finish_color)
            Ellipse(pos=(ex-dp(7), ey-dp(7)), size=(dp(14), dp(14)))


class NavigatorApp(App):
    def build(self):
        self.title = "Навигатор — 6 этаж"
        self.settings = json.loads((BASE / "settings.json").read_text(encoding="utf-8"))
        points_data = json.loads((BASE / "points.json").read_text(encoding="utf-8"))
        self.points = points_data["points"]
        self.point_by_label = {p["label"]: p for p in self.points}
        self.graph = NavigationGraph(BASE / "routes.json", self.settings["meters_per_pixel"])
        self.speed = float(self.settings["walking_speed_m_per_min"])

        root = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(6))
        controls = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(112), spacing=dp(4))
        title = Label(text="НАВИГАТОР · 6 ЭТАЖ", bold=True, font_size="18sp", size_hint_y=None, height=dp(28))
        controls.add_widget(title)

        selectors = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        self.start_spinner = Spinner(text="Откуда", values=tuple(p["label"] for p in self.points), size_hint_x=0.5)
        self.finish_spinner = Spinner(text="Куда", values=tuple(p["label"] for p in self.points), size_hint_x=0.5)
        self.start_spinner.bind(text=self._selection_changed)
        self.finish_spinner.bind(text=self._selection_changed)
        selectors.add_widget(self.start_spinner)
        selectors.add_widget(self.finish_spinner)
        controls.add_widget(selectors)

        actions = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        route_btn = Button(text="Построить маршрут", on_release=self.build_route)
        reset_btn = Button(text="Весь план", on_release=self.reset_map)
        actions.add_widget(route_btn)
        actions.add_widget(reset_btn)
        controls.add_widget(actions)
        root.add_widget(controls)

        self.status = Label(text="Выбери начальную и конечную точки.", size_hint_y=None, height=dp(36), font_size="14sp")
        root.add_widget(self.status)

        self.map_area = FloatLayout()
        self.map_width = int(self.settings["map_width"])
        self.map_height = int(self.settings["map_height"])
        self.map_widget = FloorMap(BASE / self.settings["map_image"], self.map_width, self.map_height,
                                   size=(self.map_width, self.map_height), size_hint=(None, None))
        self.scatter = Scatter(size=(self.map_width, self.map_height), size_hint=(None, None),
                               do_rotation=False, do_translation=True, do_scale=True,
                               scale_min=0.45, scale_max=4.0)
        self.scatter.add_widget(self.map_widget)
        self.scatter.bind(on_transform_with_touch=self._map_manually_changed)
        self.user_adjusted_map = False
        self.map_area.add_widget(self.scatter)
        self.map_area.bind(size=self._schedule_reset, pos=self._schedule_reset)
        root.add_widget(self.map_area)
        Clock.schedule_once(self.reset_map, 0.2)
        return root

    def _schedule_reset(self, *_):
        Clock.schedule_once(self.reset_map, 0)

    def _map_manually_changed(self, *_):
        self.user_adjusted_map = True

    def reset_map(self, *_):
        if not hasattr(self, "map_area"):
            return
        aw, ah = self.map_area.size
        if aw <= 0 or ah <= 0:
            return
        scale = min(aw / self.map_width, ah / self.map_height)
        scale = max(0.35, min(scale, 1.0))
        self.scatter.scale = scale
        self.scatter.center = self.map_area.center
        self.user_adjusted_map = False

    def fit_route(self, coords):
        if self.user_adjusted_map or not coords:
            return
        aw, ah = self.map_area.size
        if aw <= 0 or ah <= 0:
            return
        xs = [p[0] for p in coords]
        ys = [p[1] for p in coords]
        pad = 90.0
        bw = max(80.0, max(xs) - min(xs) + pad)
        bh = max(70.0, max(ys) - min(ys) + pad)
        base = min(aw / self.map_width, ah / self.map_height)
        desired = min(aw / bw, ah / bh)
        scale = max(base, min(desired, base * 2.5, 2.5))
        self.scatter.scale = scale
        self.scatter.center = self.map_area.center
        cx = (min(xs) + max(xs)) / 2.0
        cy = self.map_height - (min(ys) + max(ys)) / 2.0
        px, py = self.scatter.to_parent(cx, cy)
        self.scatter.x += self.map_area.center_x - px
        self.scatter.y += self.map_area.center_y - py

    def _selection_changed(self, *_):
        if self.start_spinner.text in self.point_by_label and self.finish_spinner.text in self.point_by_label:
            self.build_route()

    def build_route(self, *_):
        start_label = self.start_spinner.text
        finish_label = self.finish_spinner.text
        if start_label not in self.point_by_label or finish_label not in self.point_by_label:
            self.status.text = "Сначала выбери обе точки."
            return
        start = self.point_by_label[start_label]
        finish = self.point_by_label[finish_label]
        if start["node"] == finish["node"]:
            self.map_widget.set_route([self.graph.nodes[start["node"]][k] for k in ("x", "y")])
            self.status.text = "Вы уже находитесь в пункте назначения."
            return
        result = self.graph.shortest_path(start["node"], finish["node"])
        if result is None:
            self.map_widget.set_route([])
            self.status.text = "Маршрут не найден. Проверь соединения графа."
            return
        path, distance = result
        coords = self.graph.path_coordinates(path)
        self.map_widget.set_route(coords)
        Clock.schedule_once(lambda _dt: self.fit_route(coords), 0)
        minutes = distance / self.speed
        total_seconds = round(minutes * 60)
        mm, ss = divmod(total_seconds, 60)
        self.status.text = f"{distance:.0f} м · примерно {mm} мин {ss:02d} сек"


if __name__ == "__main__":
    NavigatorApp().run()
