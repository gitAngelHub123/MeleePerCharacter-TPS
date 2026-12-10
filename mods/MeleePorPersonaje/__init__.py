# Melee por personaje (Melee Per Character) - Borderlands: The Pre-Sequel
# Multiplica el daño cuerpo a cuerpo con un ajuste distinto para cada personaje.
# Cada jugador usa su propio ajuste (en cooperativo no cambia a los demás).
# Cómo: sube la base de InstigatedMeleeDamageModifier del jugador; las habilidades se siguen sumando encima.
# MIT License (c) 2026 Angel - ver LICENSE
from pathlib import Path

from mods_base import build_mod, BoolOption, SliderOption, SpinnerOption, hook, get_pc
from unrealsdk.hooks import Type

REGISTRO = Path(__file__).parent / "registro.txt"

# (fragmento del nombre de la clase, nombre que se muestra, opción)
PERSONAJES = [
    ("gladiator", "Athena"),
    ("enforcer", "Wilhelm"),
    ("lawbringer", "Nisha"),
    ("prototype", "Claptrap"),
    ("baroness", "Aurelia"),
    ("doppel", "Jack"),
]

op_activo = BoolOption("Activar", True, description="Apagado: el mod no toca el daño cuerpo a cuerpo.")
op_mult = {}
for clave, nombre in PERSONAJES:
    op_mult[clave] = SliderOption(nombre + ": daño cuerpo a cuerpo", 1, 1, 50, 1, is_integer=True,
                                  description="Multiplicador del daño cuerpo a cuerpo de " + nombre + ". 1 = normal.")

_base_original = None   # la base que tenía el juego antes del mod
_aplicado = None        # la base que puso el mod la última vez
_proximo = 0.0


def log(t):
    try:
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(str(t) + "\n")
    except Exception:
        pass


def _clave_personaje(pc):
    try:
        nombre = pc.PlayerClass._path_name().lower()
    except Exception:
        return None
    for clave, _ in PERSONAJES:
        if clave in nombre:
            return clave
    return None


def _mostrar_solo(clave):
    """En el menú solo aparece el deslizador del personaje que se está jugando."""
    for c, _ in PERSONAJES:
        op_mult[c].is_hidden = clave is not None and c != clave


def _aplicar(pc, base):
    """Cambia la base y corrige el valor actual en la misma proporción (las habilidades quedan encima)."""
    global _aplicado
    vieja = pc.InstigatedMeleeDamageModifierBaseValue
    if abs(vieja - base) < 1e-4:
        _aplicado = base
        return
    valor = pc.InstigatedMeleeDamageModifier
    pc.InstigatedMeleeDamageModifierBaseValue = base
    # valor = base + lo que suman las habilidades: se conserva lo que suman
    pc.InstigatedMeleeDamageModifier = valor - vieja + base
    _aplicado = base
    log("Base melee " + str(round(vieja, 3)) + " -> " + str(round(base, 3)) + " (valor " + str(round(valor, 3)) + " -> " + str(round(pc.InstigatedMeleeDamageModifier, 3)) + ")")


@hook("WillowGame.WillowPlayerController:PlayerTick", Type.POST)
def _tick(obj, args, ret, fn):
    global _base_original, _proximo
    pc = get_pc()
    if pc is None or obj != pc:
        return
    try:
        t = pc.WorldInfo.TimeSeconds
    except Exception:
        return
    if _proximo - t > 5:   # el reloj volvió a 0 (otro mapa)
        _proximo = 0.0
    if t < _proximo:
        return
    _proximo = t + 1.0
    try:
        clave = _clave_personaje(pc)
        _mostrar_solo(clave)
        if clave is None:
            return
        if _base_original is None:
            _base_original = pc.InstigatedMeleeDamageModifierBaseValue
            log("Personaje " + clave + ", base original " + str(_base_original))
        mult = op_mult[clave].value if op_activo.value else 1.0
        _aplicar(pc, _base_original * mult)
    except Exception as e:
        log("error tick " + str(e))


def _al_desactivar():
    pc = get_pc()
    if pc is not None and _base_original is not None:
        try:
            _aplicar(pc, _base_original)
        except Exception:
            pass


# Menú en español o inglés (igual que Lucky Player)
def _textos(ingles):
    op_activo.display_name = "Enabled" if ingles else "Activar"
    op_activo.description = ("Off: the mod doesn't touch melee damage." if ingles
                             else "Apagado: el mod no toca el daño cuerpo a cuerpo.")
    for clave, nombre in PERSONAJES:
        o = op_mult[clave]
        o.display_name = nombre + (": melee damage" if ingles else ": daño cuerpo a cuerpo")
        o.description = ("Melee damage multiplier for " + nombre + ". 1 = normal. Only your character's slider is shown."
                         if ingles else
                         "Multiplicador del daño cuerpo a cuerpo de " + nombre + ". 1 = normal. Solo aparece el de tu personaje.")
    for o in [op_activo] + list(op_mult.values()):
        o.description_title = o.display_name


def _aplicar_idioma(_op, valor):
    _textos(valor == "English")


op_idioma = SpinnerOption("Idioma / Language", "Español", ["Español", "English"], wrap_enabled=True,
                          description="Idioma del menú del mod / Mod menu language. "
                                      "Cierra y vuelve a abrir el menú / Close and reopen the menu.",
                          on_change_anytime=_aplicar_idioma)


try:
    if REGISTRO.exists() and REGISTRO.stat().st_size > 1_000_000:
        REGISTRO.write_text("", encoding="utf-8")
except Exception:
    pass
log("=== Melee por personaje 1.0.0 cargado")
build_mod(options=[op_idioma, op_activo] + [op_mult[c] for c, _ in PERSONAJES], on_disable=_al_desactivar)
_aplicar_idioma(op_idioma, op_idioma.value)
