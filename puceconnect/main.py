import os
import requests

from kivy.lang import Builder
from kivy.clock import Clock

from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton
from kivymd.uix.list import OneLineListItem, TwoLineListItem

# ================== CONFIG (PEGA TUS DATOS) ==================
SUPABASE_URL = "https://gyiuxsdlpppekrbxwfaj.supabase.co"              # ej: https://xxxxx.supabase.co
SUPABASE_ANON_KEY = "sb_publishable_bOwA3MjRP8BdBad7oZSOyA_4CmugfGZ"   # ej: sb_publishable_...
DOMAIN = "@pucese.edu.ec"
# =============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo.png").replace("\\", "/")

KV = """
ScreenManager:
    SplashScreen:
    LoginScreen:
    FeedScreen:

<SplashScreen@MDScreen>:
    name: "splash"
    md_bg_color: 0.04, 0.39, 0.81, 1

    MDBoxLayout:
        orientation: "vertical"
        padding: "24dp"
        spacing: "16dp"

        Widget:

        Image:
            source: app.logo_path
            size_hint: None, None
            size: "260dp", "260dp"
            pos_hint: {"center_x": 0.5}
            allow_stretch: True
            keep_ratio: True

        MDLabel:
            text: "Pucese App"
            halign: "center"
            font_style: "H4"
            bold: True
            theme_text_color: "Custom"
            text_color: 1,1,1,1

        MDRaisedButton:
            text: "Entrar"
            pos_hint: {"center_x": 0.5}
            md_bg_color: 0.02, 0.30, 0.70, 1
            on_release: app.go("login")

        Widget:

<LoginScreen@MDScreen>:
    name: "login"
    md_bg_color: 0.96, 0.97, 0.98, 1

    MDBoxLayout:
        orientation: "vertical"
        padding: "18dp"
        spacing: "12dp"

        MDTopAppBar:
            title: "Acceso institucional"
            md_bg_color: 0.04, 0.39, 0.81, 1

        MDLabel:
            text: "Solo se acepta: " + app.domain
            theme_text_color: "Secondary"

        MDTextField:
            id: email
            hint_text: "Correo institucional"
            mode: "rectangle"

        MDTextField:
            id: password
            hint_text: "Contraseña (mín. 6)"
            password: True
            mode: "rectangle"

        MDRaisedButton:
            text: "Iniciar sesión"
            pos_hint: {"center_x": 0.5}
            md_bg_color: 0.04, 0.39, 0.81, 1
            on_release: app.login()

        MDTextButton:
            text: "Crear cuenta"
            pos_hint: {"center_x": 0.5}
            on_release: app.signup()

<FeedScreen@MDScreen>:
    name: "feed"
    md_bg_color: 0.96, 0.97, 0.98, 1

    MDBoxLayout:
        orientation: "vertical"

        MDTopAppBar:
            title: "Feed"
            md_bg_color: 0.04, 0.39, 0.81, 1
            left_action_items: [["logout", lambda x: app.logout()]]
            right_action_items: [["refresh", lambda x: app.load_posts()]]

        MDBoxLayout:
            orientation: "vertical"
            padding: "12dp"
            spacing: "10dp"

            MDLabel:
                id: user_label
                text: ""
                theme_text_color: "Secondary"
                size_hint_y: None
                height: self.texture_size[1] + dp(6)

            MDTextField:
                id: post_text
                hint_text: "Escribe un post (tipo X)..."
                mode: "rectangle"

            MDRaisedButton:
                text: "Publicar"
                pos_hint: {"center_x": 0.5}
                md_bg_color: 0.04, 0.39, 0.81, 1
                on_release: app.create_post()

            ScrollView:
                MDList:
                    id: posts_list
"""

class PuceseApp(MDApp):
    def build(self):
        self.logo_path = LOGO_PATH
        self.domain = DOMAIN

        self.session = None
        self.user_email = ""
        self._dialog = None

        root = Builder.load_string(KV)

        # Debug útil: confirma que el logo exista
        print("LOGO_PATH =", self.logo_path)
        print("EXISTE?   =", os.path.exists(self.logo_path))

        return root

    # ---------------- UI helpers ----------------
    def go(self, screen_name: str):
        self.root.current = screen_name

    def _msg(self, text: str):
        if self._dialog:
            try:
                self._dialog.dismiss()
            except:
                pass
        self._dialog = MDDialog(
            title="Mensaje",
            text=text,
            buttons=[MDFlatButton(text="OK", on_release=lambda x: self._dialog.dismiss())]
        )
        self._dialog.open()

    def _email_ok(self, email: str) -> bool:
        return (email or "").strip().lower().endswith(self.domain.lower())

    # ---------------- Supabase headers ----------------
    def _auth_headers(self) -> dict:
        access = (self.session or {}).get("access_token", "")
        return {
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {access}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ---------------- AUTH ----------------
    def signup(self):
        email = self.root.get_screen("login").ids.email.text.strip()
        password = self.root.get_screen("login").ids.password.text.strip()

        if not self._email_ok(email):
            self._msg(f"Solo correos con {self.domain}")
            return
        if len(password) < 6:
            self._msg("Contraseña mínima: 6 caracteres")
            return

        try:
            r = requests.post(
                f"{SUPABASE_URL}/auth/v1/signup",
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json={"email": email, "password": password},
                timeout=15
            )
            print("SIGNUP ->", r.status_code, r.text)
            if r.status_code in (200, 201):
                self._msg("Cuenta creada. Ahora inicia sesión.")
            else:
                self._msg("No se pudo crear la cuenta (mira la terminal).")
        except Exception as e:
            self._msg(f"Error de red: {e}")

    def login(self):
        email = self.root.get_screen("login").ids.email.text.strip()
        password = self.root.get_screen("login").ids.password.text.strip()

        if not self._email_ok(email):
            self._msg(f"Solo correos con {self.domain}")
            return

        try:
            r = requests.post(
                f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json={"email": email, "password": password},
                timeout=15
            )
            print("LOGIN ->", r.status_code, r.text)

            if r.status_code != 200:
                self._msg("Correo o contraseña incorrectos")
                return

            self.session = r.json()
            self.user_email = email

            self.go("feed")
            self.load_posts()

        except Exception as e:
            self._msg(f"Error de red: {e}")

    def logout(self):
        self.session = None
        self.user_email = ""
        self.go("login")
        self._msg("Sesión cerrada")

    # ---------------- POSTS ----------------
    def create_post(self):
        if not self.session:
            self._msg("No hay sesión activa.")
            return

        feed = self.root.get_screen("feed")
        text = feed.ids.post_text.text.strip()

        if not text:
            self._msg("Escribe algo antes de publicar.")
            return
        if len(text) > 280:
            self._msg("Máximo 280 caracteres (tipo X).")
            return

        try:
            r = requests.post(
                f"{SUPABASE_URL}/rest/v1/posts",
                headers={**self._auth_headers(), "Prefer": "return=representation"},
                json={"user_email": self.user_email, "content": text},
                timeout=15
            )
            print("POST ->", r.status_code, r.text)

            if r.status_code not in (200, 201):
                self._msg(f"No se pudo publicar ({r.status_code}). Mira la terminal.")
                return

            feed.ids.post_text.text = ""
            self.load_posts()

        except Exception as e:
            self._msg(f"Error publicando: {e}")

    def load_posts(self):
        if not self.session:
            return

        feed = self.root.get_screen("feed")
        feed.ids.user_label.text = f"Usuario: {self.user_email}"
        feed.ids.posts_list.clear_widgets()

        try:
            r = requests.get(
                f"{SUPABASE_URL}/rest/v1/posts?select=user_email,content,created_at&order=created_at.desc",
                headers=self._auth_headers(),
                timeout=15
            )
            print("GET ->", r.status_code, r.text)

            if r.status_code != 200:
                feed.ids.posts_list.add_widget(OneLineListItem(text=f"Error cargando posts ({r.status_code})"))
                return

            data = r.json()
            if not data:
                feed.ids.posts_list.add_widget(OneLineListItem(text="Aún no hay publicaciones."))
                return

            # Simple: muestra contenido + correo
            for p in data[:50]:
                feed.ids.posts_list.add_widget(
                    TwoLineListItem(
                        text=p.get("content", ""),
                        secondary_text=p.get("user_email", "")
                    )
                )

        except Exception as e:
            self._msg(f"Error cargando posts: {e}")

if __name__ == "__main__":
    PuceseApp().run()
