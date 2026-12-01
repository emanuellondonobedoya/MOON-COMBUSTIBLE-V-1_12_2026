# -*- coding: utf-8 -*-
"""
Moon Aerolínea · Utilidades de interfaz compartidas (ui_comun.py)

  * Mensajes, selectores de periodo, visor de evidencias, conversión de tipos para tablas.
  * Contexto de permisos: cada módulo/sección declara qué permiso aplica; las tablas y botones de guardado se
    vuelven de solo lectura automáticamente si la persona solo tiene permiso de "Ver".
  * editor_auditado: tablas de registros de negocio (motivo + cláusula + bitácora campo a campo).
  * editor_gestion: tablas de gestión con filas nuevas, edición y borrado lógico en una sola operación auditada.
"""
from __future__ import annotations

import contextlib
import functools
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

import database as db
import rules_engine as R
import ui_styles as U
import vision_ocr as V

ss = st.session_state
# Celdas vacías se ven en blanco (no "None"): coherente con la regla de "espacios en blanco editables"
_editor = functools.partial(st.data_editor, placeholder="")
_tabla = functools.partial(st.dataframe, placeholder="—")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
OPC_NIVEL = ["— por rol", "Sin acceso", "Ver", "Editar", "Director"]


# ============================================================
# Mensajes
# ============================================================
def flash(msg: str, errores: list | None = None):
    ss["flash"] = (msg, errores or [])


def mostrar_flash():
    if ss.get("flash"):
        msg, errores = ss.pop("flash")
        if msg:
            st.toast(msg, icon="✅")
        for e in errores:
            st.error(e)


# ============================================================
# Permisos en la interfaz
# ============================================================
def usuario_actual() -> dict | None:
    return ss.get("usuario")


def nivel(modulo: str) -> int:
    return db.nivel(usuario_actual(), modulo)


@contextlib.contextmanager
def permiso(modulo: str):
    """Dentro del bloque, las tablas y botones de guardado respetan el nivel de la persona en 'modulo'."""
    previo = ss.get("_ctx_modulo")
    ss["_ctx_modulo"] = modulo
    try:
        yield nivel(modulo)
    finally:
        ss["_ctx_modulo"] = previo


def puede_editar(modulo: str | None = None) -> bool:
    m = modulo or ss.get("_ctx_modulo")
    return True if m is None else nivel(m) >= R.EDITAR


def requiere(modulo: str, minimo: int = R.VER):
    if nivel(modulo) < minimo:
        st.error("🔒 No tiene permisos para acceder a este módulo. Si lo necesita, pídale acceso a su director o a Gerencia.")
        st.stop()


def aviso_solo_lectura(texto="🔒 Solo lectura: su permiso en este módulo es «Ver». Para editar, pídale permiso a su director o a Gerencia."):
    st.caption(texto)


# ============================================================
# Periodos
# ============================================================
def rango_fechas(key, defecto="Este mes", opciones=("Hoy", "7 días", "30 días", "Este mes", "Mes anterior", "Este año",
                                                     "Personalizado")):
    hoy = db.hoy()
    c1, c2 = st.columns([2.4, 1.2], vertical_alignment="bottom")
    sel = c1.segmented_control("Periodo", list(opciones), default=defecto, key=f"{key}_preset", required=True) or defecto
    ini_mes = hoy.replace(day=1)
    fin_ant = ini_mes - timedelta(days=1)
    rangos = {"Hoy": (hoy, hoy), "7 días": (hoy - timedelta(days=6), hoy), "30 días": (hoy - timedelta(days=29), hoy),
              "Este mes": (ini_mes, hoy), "Mes": (ini_mes, hoy), "Mes anterior": (fin_ant.replace(day=1), fin_ant),
              "Este año": (date(hoy.year, 1, 1), hoy), "Año": (date(hoy.year, 1, 1), hoy),
              "Histórico completo": (date(2000, 1, 1), hoy), "Próximos 7 días": (hoy, hoy + timedelta(days=6))}
    if sel == "Personalizado":
        r = c2.date_input("Rango", value=(ini_mes, hoy), key=f"{key}_rango", format="DD/MM/YYYY")
        if isinstance(r, (list, tuple)):
            return (r[0], r[-1]) if len(r) else (ini_mes, hoy)
        return r, r
    d, h = rangos.get(sel, (ini_mes, hoy))
    c2.caption(f"Del {d:%d/%m/%Y} al {h:%d/%m/%Y}" if sel != "Histórico completo" else "Todo el histórico")
    return d, h


def selector_mes(key, etiqueta="Mes", n=24):
    hoy = db.hoy().replace(day=1)
    meses, d = [], hoy
    for _ in range(n):
        meses.append(d.strftime("%Y-%m"))
        d = (d - timedelta(days=1)).replace(day=1)
    return st.selectbox(etiqueta, meses, key=key, format_func=lambda p: f"{R.MESES_ES[int(p[5:])]} {p[:4]}")


def selector_periodo(key, etiqueta="Periodo"):
    opciones = R.periodos_recientes(db.hoy())
    return st.selectbox(etiqueta, opciones, key=key, format_func=R.nombre_periodo)


def limites_mes(periodo: str) -> tuple[date, date]:
    a, m = int(periodo[:4]), int(periodo[5:])
    return date(a, m, 1), (date(a + (m == 12), m % 12 + 1, 1) - timedelta(days=1))


# ============================================================
# Evidencias y tipos
# ============================================================
def visor(ruta_rel, caption=None):
    raw = V.leer_evidencia(ruta_rel) if not R.es_vacio(ruta_rel) else None
    if not raw:
        U.vacio("🖼️", "Sin imagen de soporte", "Este registro no tiene evidencia asociada o el archivo no está disponible.")
        return
    try:
        V.abrir_imagen(raw)
    except V.ImagenInvalida:
        st.error("⚠️ La evidencia existe pero está dañada o fue alterada (no es una imagen válida). "
                 "Ejecute la auditoría general y restaure el archivo desde el respaldo.")
        return
    st.image(raw, caption=caption or Path(str(ruta_rel)).name, width="stretch")


def a_objeto(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = df[c].astype(object).where(df[c].notna(), None)
    return df


def a_numero(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    return df


# ============================================================
# Guardado con cláusula
# ============================================================
def guardar_con_clausula(usuario, key, etiqueta="💾 Guardar", motivo=True, extra_ok=True, tipo="primary") -> tuple[bool, str]:
    """Bloque estándar: (motivo) + cláusula + botón deshabilitado hasta cumplir. Devuelve (pulsado, motivo).
    Si la persona no tiene permiso de edición en el contexto actual, no se muestra el bloque."""
    if not puede_editar():
        aviso_solo_lectura()
        return False, ""
    txt = U.campo_motivo(f"{key}_mot") if motivo else "Registro nuevo"
    ok = U.clausula_responsabilidad(usuario, f"{key}_cl")
    habil = ok and extra_ok and (not motivo or len(txt.strip()) >= 5)
    pulsado = st.button(etiqueta, type=tipo, disabled=not habil, key=f"{key}_btn", width="stretch")
    if motivo and not len(txt.strip()) >= 5:
        st.caption("Escriba el motivo (mínimo 5 caracteres) y marque la cláusula para habilitar el botón.")
    return pulsado, txt


def editor_auditado(df_vista: pd.DataFrame, *, key: str, tabla: str, mapa: dict, modulo: str, usuario: dict,
                    column_config: dict | None = None, height=None, column_order=None):
    """Tabla editable con trazabilidad: las columnas de 'mapa' se editan; exige motivo + cláusula.
    Las horas, duraciones y fechas digitadas como texto se interpretan en la capa de datos; un valor no reconocible
    se rechaza con mensaje (nunca se borra en silencio)."""
    if not puede_editar():
        _tabla(df_vista, hide_index=True, width="stretch", column_config=column_config or {}, height=height or "auto",
               column_order=column_order)
        aviso_solo_lectura()
        return
    version = ss.get(f"{key}_v", 0)
    k = f"{key}_{version}"
    deshab = [c for c in df_vista.columns if c not in mapa]
    _editor(df_vista, key=k, hide_index=True, width="stretch", num_rows="fixed", disabled=deshab,
            column_config=column_config or {}, height=height or "auto", column_order=column_order)
    filas = (ss.get(k) or {}).get("edited_rows") or {}
    cambios: dict[int, dict] = {}
    for idx, cols in filas.items():
        rid = int(df_vista.iloc[int(idx)]["ID"])
        for col, val in cols.items():
            if col in mapa:
                cambios.setdefault(rid, {})[mapa[col]] = val
    if not cambios:
        st.caption("✏️ Doble clic en una celda para corregirla. Se pedirá motivo y cláusula de responsabilidad.")
        return
    n = sum(len(v) for v in cambios.values())
    with st.container(border=True):
        st.markdown(f"**{n} cambio(s) sin guardar en {len(cambios)} registro(s).**")
        motivo = U.campo_motivo(f"{k}_motivo")
        ok = U.clausula_responsabilidad(usuario, f"{k}_cl")
        c1, c2 = st.columns(2)
        guardar = c1.button("💾 Guardar cambios auditados", type="primary", key=f"{k}_save", width="stretch",
                            disabled=not (ok and len(motivo.strip()) >= 5))
        if c2.button("↩️ Descartar cambios", key=f"{k}_desc", width="stretch"):
            ss[f"{key}_v"] = version + 1
            st.rerun()
    if guardar:
        errores, total = [], 0
        for rid, camb in cambios.items():
            ok2, msg, n2 = db.actualizar_registro(tabla, rid, camb, usuario, motivo, modulo)
            if ok2:
                total += n2
            else:
                errores.append(msg)
        if errores and not total:
            for e in errores:
                st.error(e)
            return
        ss[f"{key}_v"] = version + 1
        flash(f"{total} campo(s) guardados con trazabilidad.", errores)
        st.rerun()


def bloque_eliminar(tabla, ids: list, etiquetas: dict, usuario, modulo, key):
    """Borrado lógico controlado (el dato queda en la base y en la bitácora)."""
    if not puede_editar():
        return
    with st.expander("🗑️ Eliminar un registro (borrado lógico auditado)"):
        if not ids:
            st.caption("No hay registros.")
            return
        rid = st.selectbox("Registro", ids, format_func=lambda i: etiquetas.get(i, str(i)), key=f"{key}_sel")
        pulsado, motivo = guardar_con_clausula(usuario, f"{key}_del", "🗑️ Eliminar registro", tipo="secondary")
        if pulsado:
            ok, msg = db.eliminar_registro(tabla, int(rid), usuario, motivo, modulo)
            flash(msg if ok else "", [] if ok else [msg])
            st.rerun()


# ============================================================
# Tablas de gestión (filas nuevas + edición + borrado lógico)
# ============================================================
def _col_cfg(etiqueta, tipo, opciones=None, ayuda=None):
    if tipo == "fecha":
        return st.column_config.DateColumn(etiqueta, format="DD/MM/YYYY", help=ayuda)
    if tipo in ("real", "entero"):
        e = R.sin_tildes(etiqueta).upper()
        fmt = "%d" if tipo == "entero" else (
            "$ %d" if any(k in e for k in ("COP", "PRECIO", "VALOR", "TARIFA")) else
            "%.1f" if any(k in e for k in ("GAL", "LBS")) else "%.0f" if any(k in e for k in (" KG", "(KG)", "(M)", "KG)")) else None)
        return st.column_config.NumberColumn(etiqueta, help=ayuda, format=fmt)
    if tipo == "bool":
        return st.column_config.CheckboxColumn(etiqueta, help=ayuda)
    if tipo == "select":
        return st.column_config.SelectboxColumn(etiqueta, options=opciones or [], help=ayuda)
    if tipo == "hora":
        return st.column_config.TextColumn(etiqueta, help=ayuda or "HH:MM (hora Colombia)", max_chars=5)
    return st.column_config.TextColumn(etiqueta, help=ayuda)


def editor_gestion(df: pd.DataFrame, *, tabla: str, columnas: list[tuple], key: str, usuario: dict, modulo: str,
                   fijos: dict | None = None, permitir_agregar=True, permitir_borrar=True, solo_lectura_cols=(),
                   extra_vista: dict | None = None, height=None, etiqueta_guardar="💾 Guardar cambios") -> None:
    """
    columnas: [(ETIQUETA, campo_bd, tipo, opciones?, ayuda?)] con tipo en texto|real|entero|fecha|hora|bool|select.
    fijos: valores que se imponen a las filas nuevas (no se muestran como columna editable).
    extra_vista: {ETIQUETA: serie} columnas calculadas de solo lectura que se agregan a la derecha.
    """
    spec = [(c[0], c[1], c[2], c[3] if len(c) > 3 else None, c[4] if len(c) > 4 else None) for c in columnas]
    vista = pd.DataFrame({"ID": df["id"].astype(int) if not df.empty else pd.Series(dtype=int)})
    for et, campo, tipo, _, _ in spec:
        serie = df[campo] if (not df.empty and campo in df) else pd.Series([None] * len(df), dtype=object)
        if tipo == "fecha":
            serie = pd.to_datetime(serie, errors="coerce").dt.date
            serie = serie.astype(object).where(serie.notna(), None)
        elif tipo == "hora":
            serie = serie.map(lambda v: R.fmt_hora(v) or None if not R.es_vacio(v) else None).astype(object)
        elif tipo in ("real", "entero"):
            serie = pd.to_numeric(serie, errors="coerce").astype(float)
        elif tipo == "bool":
            serie = serie.map(lambda v: bool(R.a_int(v, 0)) if not R.es_vacio(v) else False).astype(bool)
        else:
            serie = serie.astype(object).where(serie.notna(), None)
        vista[et] = serie.values if len(serie) == len(vista) else None
    for et, serie in (extra_vista or {}).items():
        vista[et] = list(serie) if len(serie) == len(vista) else None
    cfg = {et: _col_cfg(et, tipo, op, ay) for et, _, tipo, op, ay in spec}
    cfg["ID"] = st.column_config.NumberColumn("ID", format="%d", disabled=True)
    if not puede_editar():
        _tabla(vista, hide_index=True, width="stretch", column_config=cfg, height=height or "auto")
        aviso_solo_lectura()
        return
    version = ss.get(f"{key}_v", 0)
    k = f"{key}_{version}"
    deshab = ["ID"] + list(solo_lectura_cols) + list((extra_vista or {}).keys())
    _editor(vista, key=k, hide_index=True, width="stretch", num_rows="dynamic" if (permitir_agregar or permitir_borrar) else "fixed",
            disabled=deshab, column_config=cfg, height=height or "auto")
    estado = ss.get(k) or {}
    mapa = {et: campo for et, campo, *_ in spec}
    editadas, nuevas, borradas = {}, [], []
    for idx, cols in (estado.get("edited_rows") or {}).items():
        rid = int(vista.iloc[int(idx)]["ID"])
        c = {mapa[col]: val for col, val in cols.items() if col in mapa}
        if c:
            editadas[rid] = c
    if permitir_agregar:
        for fila in estado.get("added_rows") or []:
            n = {mapa[col]: val for col, val in fila.items() if col in mapa}
            if any(not R.es_vacio(v) and v is not False for v in n.values()):
                nuevas.append(n)
    if permitir_borrar:
        borradas = [int(vista.iloc[int(i)]["ID"]) for i in (estado.get("deleted_rows") or []) if int(i) < len(vista)]
    total = len(editadas) + len(nuevas) + len(borradas)
    if not total:
        st.caption("✏️ Doble clic para editar" + (" · fila vacía al final para agregar" if permitir_agregar else "") +
                   (" · seleccione filas y use el ícono de papelera para eliminar" if permitir_borrar else "") + ".")
        return
    with st.container(border=True):
        partes = [f"{n} {t}" for n, t in ((len(nuevas), "nueva(s)"), (len(editadas), "editada(s)"), (len(borradas), "eliminada(s)")) if n]
        st.markdown("**Cambios sin guardar: " + ", ".join(partes) + ".**")
        motivo = U.campo_motivo(f"{k}_motivo")
        ok = U.clausula_responsabilidad(usuario, f"{k}_cl")
        c1, c2 = st.columns(2)
        guardar = c1.button(etiqueta_guardar, type="primary", key=f"{k}_save", width="stretch",
                            disabled=not (ok and len(motivo.strip()) >= 5))
        if c2.button("↩️ Descartar", key=f"{k}_desc", width="stretch"):
            ss[f"{key}_v"] = version + 1
            st.rerun()
    if guardar:
        ok2, msg, errores = db.guardar_gestion(tabla, nuevas, editadas, borradas, usuario, motivo, modulo, fijos)
        if not ok2:
            st.error(msg)
            for e in errores:
                st.warning(e)
            return
        ss[f"{key}_v"] = version + 1
        flash(msg)
        st.rerun()


def selector_nivel_html(n) -> str:
    return {0: "⛔ Sin acceso", 1: "👁️ Ver", 2: "✏️ Editar", 3: "⭐ Director", 4: "👑 Maestro"}.get(int(n or 0), "—")
