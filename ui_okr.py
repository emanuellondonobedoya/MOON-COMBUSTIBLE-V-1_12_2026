# -*- coding: utf-8 -*-
"""
Moon Aerolínea · Módulo OKR y KPI (ui_okr.py)

  * Cada director diseña para cada persona de su área: objetivos (OKR) con resultados clave, KPI con meta y tareas.
  * La persona ve SOLO lo suyo, reporta avance y marca sus tareas como cumplidas o no cumplidas.
  * El director valida tareas, registra mediciones de KPI y publica la evaluación del periodo.
  * Tableros: persona (lo propio) · director (su área) · Gerencia (todas las áreas).
La visibilidad se aplica en la capa de datos (database.cedulas_visibles), no solo en pantalla.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import database as db
import exports as X
import rules_engine as R
import ui_comun as C
import ui_styles as U
from ui_comun import XLSX, _editor, _tabla, flash, guardar_con_clausula, ss


def modulo_okr(u):
    U.page_title("OKR y KPI", "Objetivos, indicadores y tareas de cada persona · tableros de desempeño por área", "🎯")
    director = bool(u.get("director") or u.get("es_maestro"))
    secciones = ["🙋 Mis objetivos"] + (["🛠️ Diseñar para mi equipo", "✅ Seguimiento y evaluación"] if director else []) + ["📊 Tablero de desempeño"]
    sec = st.segmented_control("Sección", secciones, default=secciones[0], key="okr_sec", required=True, label_visibility="collapsed")
    c1, _ = st.columns([1, 3])
    with c1:
        periodo = C.selector_periodo("okr_periodo", "Periodo")
    if sec.startswith("🙋"):
        mis_objetivos(u, periodo)
    elif sec.startswith("🛠️"):
        disenar(u, periodo)
    elif sec.startswith("✅"):
        seguimiento(u, periodo)
    else:
        tablero(u, periodo)


# ============================================================
# Persona: lo propio
# ============================================================
def _krs_html(krs: pd.DataFrame) -> str:
    out = []
    for k in krs.itertuples():
        p = R.progreso_kr(k.valor_inicial, k.meta, k.valor_actual, k.sentido)
        pct = None if p is None else p * 100
        unidad = f" {k.unidad}" if R.texto(k.unidad) else ""
        val = f"{U.num(k.valor_actual, 1)} / {U.num(k.meta, 1)}{unidad}" if R.a_float(k.meta) is not None else "meta pendiente"
        out.append(f'<div class="okr-kr"><div>{U.e(k.descripcion)}{U.barra(pct)}</div><div class="v">{U.e(val)}<br>'
                   f'<b>{"—" if pct is None else f"{pct:.0f}%"}</b></div></div>')
    return "".join(out) or '<div class="d">Sin resultados clave definidos todavía.</div>'


def mis_objetivos(u, periodo):
    if u.get("maestro"):
        st.info("El usuario maestro no tiene objetivos personales. Use el tablero de desempeño.")
        return
    datos = db.okr_datos(u, periodo, [u["cedula"]])
    res = db.resumen_desempeno(u, periodo, [u["cedula"]])
    fila = res.iloc[0].to_dict() if not res.empty else {}
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    with c1:
        U.html(f'<div style="text-align:center">{U.anillo(fila.get("PUNTAJE"), "Mi puntaje")}</div>')
    with c2:
        U.kpi_fila([{"label": "Avance OKR", "value": f"{U.num(fila.get('AVANCE OKR %'), 0)} %" if fila.get("AVANCE OKR %") is not None else "—"},
                    {"label": "Cumplimiento KPI", "value": f"{U.num(fila.get('CUMPLIMIENTO KPI %'), 0)} %" if fila.get("CUMPLIMIENTO KPI %") is not None else "—"},
                    {"label": "Tareas cumplidas", "value": f"{fila.get('TAREAS CUMPLIDAS', 0)}/{fila.get('TAREAS', 0)}",
                     "tono": "alerta" if fila.get("TAREAS VENCIDAS") else ""},
                    {"label": "Calificación", "value": fila.get("CALIFICACIÓN", "Sin datos"), "tono": "oro"}])
    st.caption(f"{R.nombre_periodo(periodo)} · solo usted, su director y Gerencia ven esta información.")

    U.titulo("Mis objetivos (OKR)")
    obj, krs = datos["objetivos"], datos["resultados"]
    if obj.empty:
        U.vacio("🎯", "Aún no tiene objetivos en este periodo", "Su director los define en 'Diseñar para mi equipo'.")
    else:
        cols = st.columns(2)
        for i, o in enumerate(obj.itertuples()):
            k = krs[krs["objetivo_id"] == o.id] if not krs.empty else krs
            p = R.progreso_objetivo(db._lista(k))
            with cols[i % 2]:
                U.html(f'<div class="okr-card"><div class="t">{U.e(o.titulo)}</div><div class="d">{U.e(o.descripcion or "")}</div>'
                       f'{U.barra(None if p is None else p * 100)}<div class="d">Avance {"—" if p is None else f"{p * 100:.0f}%"} · '
                       f'{U.e(R.nombre_periodo(o.periodo))}</div>{_krs_html(k)}</div>')
        if not krs.empty:
            with st.expander("📈 Reportar mi avance en los resultados clave"):
                v = pd.DataFrame({"ID": krs["id"].astype(int), "RESULTADO CLAVE": krs["descripcion"],
                                  "META": pd.to_numeric(krs["meta"], errors="coerce"),
                                  "VALOR ACTUAL": pd.to_numeric(krs["valor_actual"], errors="coerce"), "NOTA": krs["nota_avance"]})
                _edicion_propia(u, v, "okr_resultados", {"VALOR ACTUAL": "valor_actual", "NOTA": "nota_avance"}, "mis_kr")

    U.titulo("Mis indicadores (KPI)")
    kpi, med = datos["kpi"], datos["mediciones"]
    if kpi.empty:
        st.caption("Sin KPI asignados.")
    else:
        meses = set(R.meses_de_periodo(periodo)) | {periodo}
        umbral = (R.a_float(db.get_param("kpi_umbral_amarillo_pct"), 90.0) or 90.0) / 100
        filas = []
        for k in kpi.itertuples():
            m = med[(med["kpi_id"] == k.id) & (med["periodo"].isin(meses))] if not med.empty else med
            valor = pd.to_numeric(m["valor"], errors="coerce").mean() if not m.empty else None
            r = R.cumplimiento_kpi(valor, k.meta, k.sentido)
            filas.append({"KPI": k.nombre, "META": R.a_float(k.meta), "UNIDAD": k.unidad, "SENTIDO": R.SENTIDOS.get(R.texto(k.sentido), "—"),
                          "RESULTADO": None if valor is None or pd.isna(valor) else float(valor),
                          "CUMPLIMIENTO %": None if r is None else round(r * 100, 1), "SEMÁFORO": U.con_icono(R.semaforo(r, umbral))})
        _tabla(pd.DataFrame(filas), hide_index=True, width="stretch",
               column_config={"CUMPLIMIENTO %": st.column_config.ProgressColumn("CUMPLIMIENTO %", min_value=0, max_value=150, format="%.0f%%")})

    U.titulo("Mis tareas", "Marque si cumplió o no. Su director valida.")
    tar = datos["tareas"]
    if tar.empty:
        st.caption("Sin tareas asignadas.")
    else:
        pend = tar[tar["estado"] == "PENDIENTE"]
        for t in pend.itertuples():
            with st.container(border=True):
                a, b, c = st.columns([3, 1, 1], vertical_alignment="center")
                lim = R.parse_fecha(t.fecha_limite)
                vencida = lim is not None and lim < db.hoy()
                a.markdown(f"**{t.titulo}**  \n{R.texto(t.descripcion)}")
                a.caption(("⛔ Vencida · " if vencida else "") + (f"Fecha límite {lim:%d/%m/%Y}" if lim else "Sin fecha límite"))
                coment = a.text_input("Comentario (opcional)", key=f"tc_{t.id}", label_visibility="collapsed", placeholder="Comentario / evidencia")
                if b.button("✅ Cumplí", key=f"tok_{t.id}", width="stretch", type="primary"):
                    ok, msg = db.marcar_tarea(u, t.id, "CUMPLIDA", coment)
                    flash(msg if ok else "", [] if ok else [msg])
                    st.rerun()
                if c.button("❌ No cumplí", key=f"tno_{t.id}", width="stretch"):
                    ok, msg = db.marcar_tarea(u, t.id, "NO_CUMPLIDA", coment)
                    flash(msg if ok else "", [] if ok else [msg])
                    st.rerun()
        hechas = tar[tar["estado"] != "PENDIENTE"]
        if not hechas.empty:
            with st.expander(f"Historial de tareas marcadas ({len(hechas)})"):
                _tabla(pd.DataFrame({"TAREA": hechas["titulo"], "LÍMITE": hechas["fecha_limite"], "MI RESPUESTA": hechas["estado"],
                                     "MI COMENTARIO": hechas["comentario_empleado"], "VALIDACIÓN": hechas["validacion_director"],
                                     "COMENTARIO DIRECTOR": hechas["comentario_director"]}), hide_index=True, width="stretch")
    ev = datos["evaluaciones"]
    ev = ev[(ev["periodo"] == periodo) & (ev["estado"] == "PUBLICADA")] if not ev.empty else ev
    if not ev.empty:
        e = ev.iloc[0]
        U.titulo("Mi evaluación del periodo")
        with st.container(border=True):
            st.markdown(f"**Puntaje final {U.num(e['puntaje_final'], 1)} · {R.calificacion_texto(R.a_float(e['puntaje_final']))}** · "
                        f"evaluó {e['evaluador_nombre']} el {e['fecha_publicacion']}")
            st.markdown(f"**Fortalezas:** {R.texto(e['fortalezas']) or '—'}  \n**Oportunidades:** {R.texto(e['oportunidades']) or '—'}  \n"
                        f"**Compromisos:** {R.texto(e['compromisos']) or '—'}")


def _edicion_propia(u, vista: pd.DataFrame, tabla: str, mapa: dict, key: str):
    k = f"{key}_{ss.get(f'{key}_v', 0)}"
    _editor(vista, key=k, hide_index=True, width="stretch", num_rows="fixed", disabled=[c for c in vista.columns if c not in mapa])
    cambios = (ss.get(k) or {}).get("edited_rows") or {}
    if cambios:
        pulsado, motivo = guardar_con_clausula(u, f"{k}_g", "💾 Guardar mi avance")
        if pulsado:
            editadas = {int(vista.iloc[int(i)]["ID"]): {mapa[c]: v for c, v in cols.items() if c in mapa} for i, cols in cambios.items()}
            ok, msg, errs = db.guardar_gestion(tabla, [], editadas, [], u, motivo, "OKR")
            ss[f"{key}_v"] = ss.get(f"{key}_v", 0) + 1
            flash(msg if ok else "", [] if ok else [msg] + errs)
            st.rerun()


# ============================================================
# Director: diseñar
# ============================================================
def _selector_persona(u, key) -> dict | None:
    eq = db.equipo_de(u)
    eq = eq[eq["activo"].fillna(1).astype(int) == 1] if not eq.empty else eq
    if eq.empty:
        U.vacio("👥", "No tiene personas a cargo", "Gerencia asigna el área y la dirección en 'Mi equipo y permisos'.")
        return None
    ced = st.selectbox("Persona", eq["cedula"].tolist(), key=key,
                       format_func=lambda c: f"{eq.loc[eq['cedula'] == c, 'nombre'].iloc[0]} · "
                                             f"{R.texto(eq.loc[eq['cedula'] == c, 'cargo'].iloc[0]) or eq.loc[eq['cedula'] == c, 'rol'].iloc[0]} · "
                                             f"{R.texto(eq.loc[eq['cedula'] == c, 'area'].iloc[0])}")
    return eq[eq["cedula"] == ced].iloc[0].to_dict()


def disenar(u, periodo):
    st.caption(f"Defina objetivos, resultados clave, KPI y tareas de cada persona para {R.nombre_periodo(periodo)}. "
               "Todo es editable en las tablas (fila vacía al final para agregar).")
    p = _selector_persona(u, "okr_dis_persona")
    if not p:
        return
    ced, area = p["cedula"], p.get("area")
    datos = db.okr_datos(u, periodo, [ced])
    obj = datos["objetivos"]
    U.titulo("Objetivos (OKR)", "Un objetivo inspira; sus resultados clave lo hacen medible.")
    C.editor_gestion(obj, tabla="okr_objetivos", key=f"okr_obj_{ced}_{periodo}", usuario=u, modulo="OKR",
                     fijos={"empleado_cedula": ced, "area": area},
                     columnas=[("OBJETIVO", "titulo", "texto"), ("DESCRIPCIÓN", "descripcion", "texto"),
                               ("PERIODO", "periodo", "select", R.periodos_recientes(db.hoy()) + R.periodos_futuros(db.hoy())),
                               ("PESO", "peso", "real", None, "Importancia relativa (vacío = 1)"),
                               ("ESTADO", "estado", "select", ["ACTIVO", "CERRADO", "CANCELADO"])])
    if not obj.empty:
        sel = st.selectbox("Resultados clave del objetivo", obj["id"].astype(int).tolist(), key=f"okr_obj_sel_{ced}",
                           format_func=lambda i: obj.loc[obj["id"] == i, "titulo"].iloc[0])
        krs = datos["resultados"]
        krs = krs[krs["objetivo_id"] == sel] if not krs.empty else krs
        C.editor_gestion(krs, tabla="okr_resultados", key=f"okr_kr_{sel}", usuario=u, modulo="OKR", fijos={"objetivo_id": sel},
                         columnas=[("RESULTADO CLAVE", "descripcion", "texto"), ("UNIDAD", "unidad", "texto"),
                                   ("VALOR INICIAL", "valor_inicial", "real"), ("META", "meta", "real"), ("VALOR ACTUAL", "valor_actual", "real"),
                                   ("SENTIDO", "sentido", "select", ["MAYOR", "MENOR"], "MAYOR = más es mejor · MENOR = menos es mejor"),
                                   ("PESO", "peso", "real"), ("NOTA", "nota_avance", "texto")])
    U.titulo("Indicadores (KPI)", "Se miden cada mes o trimestre contra su meta.")
    C.editor_gestion(datos["kpi"], tabla="kpi_definiciones", key=f"okr_kpi_{ced}", usuario=u, modulo="OKR",
                     fijos={"empleado_cedula": ced, "area": area},
                     columnas=[("KPI", "nombre", "texto"), ("CÓMO SE MIDE", "descripcion", "texto"), ("UNIDAD", "unidad", "texto"),
                               ("META", "meta", "real"), ("SENTIDO", "sentido", "select", ["MAYOR", "MENOR"]),
                               ("FRECUENCIA", "frecuencia", "select", ["MENSUAL", "TRIMESTRAL"]), ("PESO", "peso", "real")])
    U.titulo("Tareas", "La persona las marca como cumplidas o no; usted las valida.")
    tar = datos["tareas"]
    objetivos = {int(i): t for i, t in zip(obj["id"], obj["titulo"])} if not obj.empty else {}
    C.editor_gestion(tar, tabla="okr_tareas", key=f"okr_tar_{ced}", usuario=u, modulo="OKR", fijos={"empleado_cedula": ced, "area": area},
                     columnas=[("TAREA", "titulo", "texto"), ("DESCRIPCIÓN", "descripcion", "texto"), ("FECHA LÍMITE", "fecha_limite", "fecha"),
                               ("OBJETIVO (ID)", "objetivo_id", "entero", None, "Opcional: " + ", ".join(f"{k}={v[:25]}" for k, v in objetivos.items())),
                               ("ESTADO", "estado", "select", list(R.ESTADOS_TAREA)),
                               ("VALIDACIÓN", "validacion_director", "select", list(R.VALIDACIONES_TAREA)),
                               ("COMENTARIO DIRECTOR", "comentario_director", "texto")])
    with st.expander("📋 Asignar la misma tarea o KPI a varias personas"):
        eq = db.equipo_de(u)
        personas = st.multiselect("Personas", eq["cedula"].tolist(), key="okr_lote_p", placeholder="Seleccione…",
                                  format_func=lambda c: eq.loc[eq["cedula"] == c, "nombre"].iloc[0])
        tipo = st.segmented_control("Asignar", ["Tarea", "KPI"], default="Tarea", key="okr_lote_t", required=True)
        a, b, c = st.columns(3)
        titulo = a.text_input("Nombre", key="okr_lote_n")
        if tipo == "Tarea":
            limite = b.date_input("Fecha límite", db.hoy(), key="okr_lote_f", format="DD/MM/YYYY")
            desc = c.text_input("Descripción", key="okr_lote_d")
        else:
            meta = b.text_input("Meta", key="okr_lote_m")
            sentido = c.selectbox("Sentido", ["MAYOR", "MENOR"], key="okr_lote_s")
        pulsado, motivo = guardar_con_clausula(u, "okr_lote", f"Asignar a {len(personas)} persona(s)",
                                               extra_ok=bool(personas and R.texto(titulo)))
        if pulsado:
            areas = {r["cedula"]: r["area"] for r in db._lista(eq)}
            if tipo == "Tarea":
                filas = [{"empleado_cedula": c2, "area": areas.get(c2), "titulo": titulo, "descripcion": desc, "fecha_limite": limite,
                          "estado": "PENDIENTE", "validacion_director": "PENDIENTE"} for c2 in personas]
                ok, msg, errs = db.guardar_gestion("okr_tareas", filas, {}, [], u, motivo, "OKR")
            else:
                filas = [{"empleado_cedula": c2, "area": areas.get(c2), "nombre": titulo, "meta": meta, "sentido": sentido,
                          "frecuencia": "MENSUAL"} for c2 in personas]
                ok, msg, errs = db.guardar_gestion("kpi_definiciones", filas, {}, [], u, motivo, "OKR")
            flash(msg if ok else "", [] if ok else [msg] + errs)
            st.rerun()


# ============================================================
# Director: seguimiento y evaluación
# ============================================================
def seguimiento(u, periodo):
    datos = db.okr_datos(u, None)
    tar = datos["tareas"]
    por_validar = tar[(tar["estado"] != "PENDIENTE") & (tar["validacion_director"] == "PENDIENTE") &
                      (tar["empleado_cedula"] != u["cedula"])] if not tar.empty else tar
    nombres = {r["cedula"]: r["nombre"] for r in db._lista(db.df_usuarios())}
    U.titulo(f"Tareas por validar ({len(por_validar)})")
    if por_validar.empty:
        st.caption("No hay tareas pendientes de validación.")
    for t in por_validar.itertuples():
        with st.container(border=True):
            a, b, c = st.columns([3, 1, 1], vertical_alignment="center")
            a.markdown(f"**{t.titulo}** · {nombres.get(t.empleado_cedula, t.empleado_cedula)}  \n"
                       f"Respuesta: **{'✅ Cumplida' if t.estado == 'CUMPLIDA' else '❌ No cumplida'}** · "
                       f"{R.texto(t.comentario_empleado) or 'sin comentario'}")
            com = a.text_input("Comentario", key=f"vc_{t.id}", label_visibility="collapsed", placeholder="Comentario del director")
            if b.button("👍 Aprobar", key=f"va_{t.id}", width="stretch", type="primary"):
                ok, msg = db.validar_tarea(u, t.id, "APROBADA", com)
                flash(msg if ok else "", [] if ok else [msg])
                st.rerun()
            if c.button("👎 Rechazar", key=f"vr_{t.id}", width="stretch"):
                ok, msg = db.validar_tarea(u, t.id, "RECHAZADA", com)
                flash(msg if ok else "", [] if ok else [msg])
                st.rerun()

    U.titulo("Registrar mediciones de KPI", "Digite el resultado de cada indicador en el mes. Queda en la bitácora.")
    mes = C.selector_mes("okr_med_mes", "Mes de la medición")
    kpi, med = datos["kpi"], datos["mediciones"]
    kpi = kpi[kpi["empleado_cedula"] != u["cedula"]] if not kpi.empty else kpi
    if kpi.empty:
        st.caption("Sin KPI definidos para su equipo.")
    else:
        actual = med[med["periodo"] == mes] if not med.empty else med
        valores = {int(r["kpi_id"]): r for r in db._lista(actual)}
        v = pd.DataFrame({"KPI_ID": kpi["id"].astype(int), "PERSONA": kpi["empleado_cedula"].map(lambda c: nombres.get(c, c)),
                          "KPI": kpi["nombre"], "META": pd.to_numeric(kpi["meta"], errors="coerce"), "UNIDAD": kpi["unidad"],
                          "RESULTADO": [R.a_float((valores.get(int(i)) or {}).get("valor")) for i in kpi["id"]],
                          "NOTA": [(valores.get(int(i)) or {}).get("nota") for i in kpi["id"]]})
        v = C.a_numero(v, ["RESULTADO"])
        k = f"okr_med_{mes}_{ss.get('okr_med_v', 0)}"
        _editor(v, key=k, hide_index=True, width="stretch", num_rows="fixed", disabled=["KPI_ID", "PERSONA", "KPI", "META", "UNIDAD"],
                column_config={"KPI_ID": st.column_config.NumberColumn("ID", format="%d")})
        cambios = (ss.get(k) or {}).get("edited_rows") or {}
        if cambios:
            pulsado, motivo = guardar_con_clausula(u, f"{k}_g", "💾 Guardar mediciones")
            if pulsado:
                nuevas, editadas = [], {}
                for i, cols in cambios.items():
                    kid = int(v.iloc[int(i)]["KPI_ID"])
                    datos_m = {"valor": cols.get("RESULTADO", v.iloc[int(i)]["RESULTADO"]), "nota": cols.get("NOTA", v.iloc[int(i)]["NOTA"])}
                    if kid in valores:
                        editadas[int(valores[kid]["id"])] = datos_m
                    else:
                        nuevas.append({"kpi_id": kid, "periodo": mes, **datos_m})
                ok, msg, errs = db.guardar_gestion("kpi_mediciones", nuevas, editadas, [], u, motivo, "OKR")
                ss["okr_med_v"] = ss.get("okr_med_v", 0) + 1
                flash(msg if ok else "", [] if ok else [msg] + errs)
                st.rerun()

    U.titulo("Evaluación del periodo", f"{R.nombre_periodo(periodo)}: puntajes calculados + su valoración (0-100) y comentarios.")
    p = _selector_persona(u, "okr_ev_persona")
    if not p:
        return
    res = db.resumen_desempeno(u, periodo, [p["cedula"]])
    fila = res.iloc[0].to_dict() if not res.empty else {}
    previa = datos["evaluaciones"]
    previa = previa[(previa["empleado_cedula"] == p["cedula"]) & (previa["periodo"] == periodo)] if not previa.empty else previa
    prev = previa.iloc[0].to_dict() if not previa.empty else {}
    c1, c2 = st.columns([1, 2.4], vertical_alignment="center")
    with c1:
        U.html(f'<div style="text-align:center">{U.anillo(fila.get("PUNTAJE"), "Puntaje actual")}</div>')
    with c2:
        U.kpi_fila([{"label": "OKR", "value": f"{U.num(fila.get('AVANCE OKR %'), 0)} %" if fila.get("AVANCE OKR %") is not None else "—"},
                    {"label": "KPI", "value": f"{U.num(fila.get('CUMPLIMIENTO KPI %'), 0)} %" if fila.get("CUMPLIMIENTO KPI %") is not None else "—"},
                    {"label": "Tareas", "value": f"{U.num(fila.get('CUMPLIMIENTO TAREAS %'), 0)} %" if fila.get("CUMPLIMIENTO TAREAS %") is not None else "—"},
                    {"label": "Estado", "value": prev.get("estado", "SIN EVALUAR")}])
    k = f"okr_ev_{p['cedula']}_{periodo}"
    pdir = st.slider("Valoración del director (0-100)", 0, 100, int(R.a_float(prev.get("puntaje_director"), 75) or 75), key=f"{k}_s",
                     help="Competencias, actitud y valores Moon que los números no capturan.")
    a, b, c = st.columns(3)
    fort = a.text_area("Fortalezas", R.texto(prev.get("fortalezas")), key=f"{k}_f")
    opo = b.text_area("Oportunidades de mejora", R.texto(prev.get("oportunidades")), key=f"{k}_o")
    comp = c.text_area("Compromisos", R.texto(prev.get("compromisos")), key=f"{k}_c")
    ok_cl = U.clausula_responsabilidad(u, f"{k}_cl")
    b1, b2 = st.columns(2)
    datos_ev = {"puntaje_director": pdir, "fortalezas": fort, "oportunidades": opo, "compromisos": comp}
    if b1.button("💾 Guardar borrador", key=f"{k}_b", disabled=not ok_cl, width="stretch"):
        ok, msg = db.guardar_evaluacion(u, p["cedula"], periodo, datos_ev, False)
        flash(msg if ok else "", [] if ok else [msg])
        st.rerun()
    if b2.button("📣 Publicar evaluación al empleado", key=f"{k}_p", disabled=not ok_cl, type="primary", width="stretch"):
        ok, msg = db.guardar_evaluacion(u, p["cedula"], periodo, datos_ev, True)
        flash(msg if ok else "", [] if ok else [msg])
        st.rerun()


# ============================================================
# Tableros de desempeño
# ============================================================
def tablero(u, periodo):
    maestro = bool(u.get("es_maestro"))
    if maestro:
        alcance = "Toda la empresa"
        st.caption("👑 Gerencia ve todas las áreas.")
    elif u.get("director"):
        alcance = f"Área {R.texto(u.get('area')).title()}"
        st.caption(f"⭐ Usted ve su área ({R.texto(u.get('area')).title()}) y a usted mismo.")
    else:
        alcance = "Personal"
        st.caption("🙋 Usted ve solo su propio desempeño.")
    res = db.resumen_desempeno(u, periodo)
    if res.empty:
        U.vacio("📊", "Sin personas para mostrar", "Cree objetivos, KPI y tareas para ver el tablero.")
        return
    if maestro:
        areas = sorted(res["AREA"].dropna().unique())
        filtro = st.pills("Áreas", areas, selection_mode="multi", key="okr_tab_areas")
        if filtro:
            res = res[res["AREA"].isin(filtro)]
    con = res[res["PUNTAJE"].notna()]
    U.kpi_fila([{"label": "Personas", "value": f"{len(res)}", "nota": alcance},
                {"label": "Puntaje promedio", "value": U.num(con["PUNTAJE"].mean(), 1) if not con.empty else "—", "tono": "oro"},
                {"label": "Tareas cumplidas", "value": f"{int(res['TAREAS CUMPLIDAS'].sum())}/{int(res['TAREAS'].sum())}"},
                {"label": "Tareas vencidas", "value": f"{int(res['TAREAS VENCIDAS'].sum())}", "tono": "alerta" if res["TAREAS VENCIDAS"].sum() else "bien"},
                {"label": "KPI en rojo", "value": f"{int(res['KPI EN ROJO'].sum())}", "tono": "mal" if res["KPI EN ROJO"].sum() else "bien"}])
    g1, g2 = st.columns(2)
    with g1:
        r = con.sort_values("PUNTAJE")
        fig = None
        if not r.empty:
            colores = [U.color_pct(x) for x in r["PUNTAJE"]]
            fig = go.Figure(go.Bar(x=r["PUNTAJE"], y=r["NOMBRE"], orientation="h", marker_color=colores,
                                   text=[f"{x:.0f} · {R.calificacion_texto(x)}" for x in r["PUNTAJE"]], textposition="outside",
                                   cliponaxis=False, hovertemplate="%{y}: %{x:.1f}<extra></extra>"))
            fig.add_vline(x=75, line_dash="dot", line_color=U.MUTED, annotation_text="Cumple (75)", annotation_font_color=U.MUTED)
            fig.update_layout(title="Puntaje por persona (0-100)")
            fig.update_xaxes(range=[0, 125])
            fig = U.estilo(fig, max(280, 80 + 34 * len(r)))
            fig.update_layout(bargap=U.proporcion_barras(len(r)))
        U.mostrar(fig, "Aún no hay puntajes: registre avances, mediciones o tareas.", key="okr_g_rank")
        st.caption("🟢 ≥ 90 Sobresaliente · 🟡 70-89 · 🔴 < 70 · línea punteada = Cumple (75)")
    with g2:
        comp = res.groupby("AREA", as_index=False)[["AVANCE OKR %", "CUMPLIMIENTO KPI %", "CUMPLIMIENTO TAREAS %"]].mean()
        comp = comp.dropna(how="all", subset=["AVANCE OKR %", "CUMPLIMIENTO KPI %", "CUMPLIMIENTO TAREAS %"])
        fig = None
        if not comp.empty:
            fig = go.Figure()
            for i, (col, nombre) in enumerate((("AVANCE OKR %", "OKR"), ("CUMPLIMIENTO KPI %", "KPI"), ("CUMPLIMIENTO TAREAS %", "Tareas"))):
                fig.add_bar(x=comp["AREA"], y=comp[col], name=nombre, marker_color=U.PALETA[i],
                            text=comp[col].map(lambda x: "" if pd.isna(x) else f"{x:.0f}%"), textposition="outside", cliponaxis=False)
            fig.update_layout(barmode="group", title="Componentes del desempeño por área (%)")
            fig.update_yaxes(range=[0, 118], ticksuffix=" %")
            fig = U.estilo(fig)
            fig.update_layout(bargap=U.proporcion_barras(len(comp) * 2))
        U.mostrar(fig, "Sin componentes medidos en el periodo.", key="okr_g_comp")
    g1, g2 = st.columns(2)
    with g1:
        est = pd.DataFrame({"ESTADO": ["Cumplidas", "No cumplidas / rechazadas", "Vencidas sin marcar", "Pendientes en plazo"],
                            "N": [int(res["TAREAS CUMPLIDAS"].sum()), int(res["TAREAS NO CUMPLIDAS"].sum()),
                                  int(res["TAREAS VENCIDAS"].sum()), int(res["TAREAS PENDIENTES"].sum())]})
        colores = {"Cumplidas": U.ESTADO_GRAF["VERDE"], "No cumplidas / rechazadas": U.ESTADO_GRAF["ROJO"],
                   "Vencidas sin marcar": U.ESTADO_GRAF["AMARILLO"], "Pendientes en plazo": U.ESTADO_GRAF["GRIS"]}
        U.mostrar(U.dona(est, "ESTADO", "N", "Estado de las tareas", f"{int(est['N'].sum())}<br>tareas", colores),
                  "Sin tareas registradas.", key="okr_g_tar")
    with g2:
        fig = None
        hist = []
        for m in reversed(R.periodos_recientes(db.hoy(), n_meses=6, n_trimestres=0)):
            rm = db.resumen_desempeno(u, m, res["CEDULA"].tolist())
            if not rm.empty and rm["PUNTAJE"].notna().any():
                hist.append({"MES": R.nombre_periodo(m), "PUNTAJE": rm["PUNTAJE"].mean()})
        if len(hist) >= 2:
            h = pd.DataFrame(hist)
            fig = go.Figure(go.Scatter(x=h["MES"], y=h["PUNTAJE"], mode="lines+markers+text", line=dict(color=U.SERIE, width=2.5),
                                       marker=dict(size=9, color=U.SERIE, line=dict(color="white", width=2)),
                                       text=h["PUNTAJE"].map(lambda x: f"{x:.0f}"), textposition="top center"))
            fig.update_layout(title="Tendencia del puntaje promedio (últimos 6 meses)")
            fig.update_yaxes(range=[0, 105])
            fig = U.estilo(fig)
        U.mostrar(fig, "La tendencia aparece cuando hay al menos dos meses con puntaje.", key="okr_g_trend")
    vista = res.drop(columns=["CEDULA"])
    _tabla(vista, hide_index=True, width="stretch",
           column_config={"PUNTAJE": st.column_config.ProgressColumn("PUNTAJE", min_value=0, max_value=100, format="%.0f"),
                          "AVANCE OKR %": st.column_config.NumberColumn(format="%.0f %%"),
                          "CUMPLIMIENTO KPI %": st.column_config.NumberColumn(format="%.0f %%"),
                          "CUMPLIMIENTO TAREAS %": st.column_config.NumberColumn(format="%.0f %%")})
    st.download_button("⬇️ Descargar tablero de desempeño (Excel)", X.excel_desempeno(vista, {}, periodo, u),
                       f"Moon_Desempeno_OKR_{periodo}.xlsx", XLSX, key="okr_dl")
