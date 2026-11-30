from io import BytesIO
import json
import os
import subprocess
import threading
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageDraw
import requests

# Configuración estética general
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

ARCHIVO_BIBLIOTECA = "diamond_biblioteca.json"

# Paleta de colores "Diamond UI"
COLOR_FONDO = "#090d16"
COLOR_SIDEBAR = "#0f172a"
COLOR_TARJETA = "#1e293b"
COLOR_TARJETA_HOVER = "#334155"
COLOR_DIAMANTE = "#38bdf8"
COLOR_DIAMANTE_HOVER = "#0284c7"
COLOR_JUGAR = "#10b981"
COLOR_JUGAR_HOVER = "#059669"

ETIQUETAS_TIENDA = {
    "Steam": "#1b2838",
    "Epic Games": "#2a2a2a",
    "GOG": "#5c2d91",
    "itch.io": "#fa5c5c",
    "Local": "#334155",
}


class DiamondLauncher(ctk.CTk):

  def __init__(self):
    super().__init__()

    self.title("Diamond Launcher")
    self.geometry("1180x720")
    self.minsize(960, 600)
    self.configure(fg_color=COLOR_FONDO)

    self.juegos = self.cargar_biblioteca()
    self.filtro_actual = "Todos"
    self.juego_seleccionado = self.juegos if self.juegos else None
    self.cache_imagenes = {}

    self.grid_columnconfigure(1, weight=1)
    self.grid_rowconfigure(0, weight=1)

    self.construir_sidebar()
    self.construir_area_principal()
    self.refrescar_vista()

  # ==========================================
  # PERSISTENCIA DE DATOS
  # ==========================================
  def cargar_biblioteca(self):
    if os.path.exists(ARCHIVO_BIBLIOTECA):
      try:
        with open(ARCHIVO_BIBLIOTECA, "r", encoding="utf-8") as f:
          return json.load(f)
      except Exception:
        return []
    return []

  def guardar_biblioteca(self):
    with open(ARCHIVO_BIBLIOTECA, "w", encoding="utf-8") as f:
      json.dump(self.juegos, f, indent=4, ensure_ascii=False)

  # ==========================================
  # GENERADOR DE LOGO DIAMANTE PROPIO
  # ==========================================
  def crear_logo_diamante(self, size=38):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    m = size // 2
    # Polígono exterior celeste brillante
    draw.polygon(
        [(m, 2), (size - 2, m - 4), (m, size - 2), (2, m - 4)],
        fill="#38bdf8",
    )
    # Faceta superior clara
    draw.polygon(
        [(m, 2), (size - 2, m - 4), (m, m + 2), (2, m - 4)],
        fill="#7dd3fc",
    )
    # Brillo central blanco
    draw.polygon(
        [(m, 6), (m + 7, m - 4), (m, m), (m - 7, m - 4)],
        fill="#e0f2fe",
    )
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))

  # ==========================================
  # BARRA LATERAL (MENÚ Y FILTROS)
  # ==========================================
  def construir_sidebar(self):
    self.sidebar = ctk.CTkFrame(
        self, width=230, corner_radius=0, fg_color=COLOR_SIDEBAR
    )
    self.sidebar.grid(row=0, column=0, sticky="nsew")
    self.sidebar.grid_propagate(False)

    # Cabecera con Logo
    header_logo = ctk.CTkFrame(self.sidebar, fg_color="transparent")
    header_logo.pack(fill="x", padx=20, pady=(25, 20))

    logo_img = self.crear_logo_diamante(36)
    ctk.CTkLabel(header_logo, image=logo_img, text="").pack(side="left")

    title_box = ctk.CTkFrame(header_logo, fg_color="transparent")
    title_box.pack(side="left", padx=10)
    ctk.CTkLabel(
        title_box,
        text="DIAMOND",
        font=("Segoe UI", 18, "bold"),
        text_color="#f8fafc",
    ).pack(anchor="w")
    ctk.CTkLabel(
        title_box,
        text="LAUNCHER",
        font=("Segoe UI", 10, "bold"),
        text_color=COLOR_DIAMANTE,
    ).pack(anchor="w")

    # Botón Principal: Añadir Juego
    btn_add = ctk.CTkButton(
        self.sidebar,
        text="+ Añadir Juego",
        height=42,
        corner_radius=8,
        font=("Segoe UI", 14, "bold"),
        fg_color=COLOR_DIAMANTE,
        hover_color=COLOR_DIAMANTE_HOVER,
        text_color="#090d16",
        command=self.abrir_modal_agregar,
    )
    btn_add.pack(fill="x", padx=20, pady=(5, 25))

    # Sección Filtros
    ctk.CTkLabel(
        self.sidebar,
        text="PLATAFORMAS",
        font=("Segoe UI", 11, "bold"),
        text_color="#64748b",
    ).pack(anchor="w", padx=22, pady=(0, 8))

    self.botones_filtro = {}
    categorias = ["Todos", "Steam", "Epic Games", "GOG", "itch.io", "Local"]

    for cat in categorias:
      btn = ctk.CTkButton(
          self.sidebar,
          text=f"  {cat}",
          anchor="w",
          height=36,
          corner_radius=6,
          font=("Segoe UI", 13),
          fg_color="transparent",
          hover_color=COLOR_TARJETA,
          text_color="#cbd5e1",
          command=lambda c=cat: self.cambiar_filtro(c),
      )
      btn.pack(fill="x", padx=15, pady=2)
      self.botones_filtro[cat] = btn

    # Pie de barra lateral
    ctk.CTkLabel(
        self.sidebar,
        text="v1.0 • Diamond Edition",
        font=("Segoe UI", 11),
        text_color="#475569",
    ).pack(side="bottom", pady=15)

  def cambiar_filtro(self, categoria):
    self.filtro_actual = categoria
    for cat, btn in self.botones_filtro.items():
      if cat == categoria:
        btn.configure(
            fg_color=COLOR_TARJETA,
            text_color=COLOR_DIAMANTE,
            font=("Segoe UI", 13, "bold"),
        )
      else:
        btn.configure(
            fg_color="transparent",
            text_color="#cbd5e1",
            font=("Segoe UI", 13),
        )
    self.renderizar_cuadricula()

  # ==========================================
  # ÁREA PRINCIPAL (HERO + CUADRÍCULA)
  # ==========================================
  def construir_area_principal(self):
    self.main_area = ctk.CTkFrame(
        self, corner_radius=0, fg_color=COLOR_FONDO
    )
    self.main_area.grid(row=0, column=1, sticky="nsew")
    self.main_area.grid_rowconfigure(2, weight=1)
    self.main_area.grid_columnconfigure(0, weight=1)

    # 1. Barra Superior (Buscador)
    top_bar = ctk.CTkFrame(self.main_area, height=60, fg_color="transparent")
    top_bar.grid(row=0, column=0, sticky="ew", padx=25, pady=(15, 5))

    self.lbl_seccion = ctk.CTkLabel(
        top_bar,
        text="Tu Biblioteca",
        font=("Segoe UI", 22, "bold"),
        text_color="#f8fafc",
    )
    self.lbl_seccion.pack(side="left")

    self.entry_buscar = ctk.CTkEntry(
        top_bar,
        placeholder_text="🔍 Buscar en tu colección...",
        width=260,
        height=36,
        corner_radius=18,
        fg_color=COLOR_SIDEBAR,
        border_color="#1e293b",
    )
    self.entry_buscar.pack(side="right")
    self.entry_buscar.bind("<KeyRelease>", lambda e: self.renderizar_cuadricula())

    # 2. Banner Hero Destacado
    self.hero_frame = ctk.CTkFrame(
        self.main_area,
        height=210,
        corner_radius=14,
        fg_color=COLOR_SIDEBAR,
        border_width=1,
        border_color="#1e293b",
    )
    self.hero_frame.grid(row=1, column=0, sticky="ew", padx=25, pady=10)
    self.hero_frame.grid_propagate(False)

    # 3. Cuadrícula de Juegos con Scroll
    self.scroll_grid = ctk.CTkScrollableFrame(
        self.main_area, fg_color="transparent"
    )
    self.scroll_grid.grid(row=2, column=0, sticky="nsew", padx=20, pady=(5, 15))

  def refrescar_vista(self):
    self.cambiar_filtro(self.filtro_actual)
    self.renderizar_hero()

  # ==========================================
  # BANNER HERO SUPERIOR
  # ==========================================
  def renderizar_hero(self):
    for w in self.hero_frame.winfo_children():
      w.destroy()

    if not self.juego_seleccionado:
      ctk.CTkLabel(
          self.hero_frame,
          text="Bienvenido a Diamond Launcher",
          font=("Segoe UI", 22, "bold"),
          text_color="#f8fafc",
      ).pack(pady=(55, 5))
      ctk.CTkLabel(
          self.hero_frame,
          text=(
              "Haz clic en '+ Añadir Juego' para importar títulos de Steam,"
              " Epic, GOG, itch.io o tu PC."
          ),
          font=("Segoe UI", 13),
          text_color="#94a3b8",
      ).pack()
      return

    juego = self.juego_seleccionado

    # Imagen panorámica a la izquierda
    lbl_banner = ctk.CTkLabel(
        self.hero_frame,
        text="Cargando arte...",
        width=360,
        height=175,
        fg_color="#090d16",
        corner_radius=10,
        text_color="#475569",
    )
    lbl_banner.pack(side="left", padx=18, pady=18)
    self.cargar_arte_steam(
        juego.get("appid", ""), "banner", (360, 175), lbl_banner
    )

    # Detalles y botón de acción a la derecha
    panel_info = ctk.CTkFrame(self.hero_frame, fg_color="transparent")
    panel_info.pack(side="left", fill="both", expand=True, padx=10, pady=20)

    plataforma = juego.get("plataforma", "Local")
    badge = ctk.CTkLabel(
        panel_info,
        text=f"  {plataforma.upper()}  ",
        fg_color=ETIQUETAS_TIENDA.get(plataforma, "#334155"),
        text_color="#f8fafc",
        corner_radius=6,
        font=("Segoe UI", 10, "bold"),
    )
    badge.pack(anchor="w")

    ctk.CTkLabel(
        panel_info,
        text=juego["nombre"],
        font=("Segoe UI", 26, "bold"),
        text_color="#f8fafc",
    ).pack(anchor="w", pady=(6, 2))

    inicios = juego.get("veces_jugado", 0)
    ctk.CTkLabel(
        panel_info,
        text=f"Sesiones jugadas: {inicios}  •  Listo para iniciar",
        font=("Segoe UI", 12),
        text_color="#94a3b8",
    ).pack(anchor="w")

    # Botonera inferior del Hero
    acciones = ctk.CTkFrame(panel_info, fg_color="transparent")
    acciones.pack(anchor="w", pady=(18, 0))

    ctk.CTkButton(
        acciones,
        text="▶  JUGAR AHORA",
        width=170,
        height=42,
        corner_radius=8,
        font=("Segoe UI", 14, "bold"),
        fg_color=COLOR_JUGAR,
        hover_color=COLOR_JUGAR_HOVER,
        command=lambda: self.lanzar_juego(juego),
    ).pack(side="left")

