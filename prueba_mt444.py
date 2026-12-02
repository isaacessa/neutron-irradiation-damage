import openmc
import matplotlib.pyplot as plt
import math

# ------------------------------------------------------------
# Identificar el material
# ------------------------------------------------------------

fe56 = openmc.Material(
    material_id=1,
    name="Fe-56 puro"
)


# ------------------------------------------------------------
# Añadir únicamente Fe-56
# ------------------------------------------------------------

fe56.add_nuclide(
    "Fe56",
    1.0,
    percent_type="ao"
)


# ------------------------------------------------------------
# Definir la densidad másica
# ------------------------------------------------------------

fe56.set_density(
    "g/cm3",
    7.874
)


# ============================================================
# 2. SUPERFICIES ESFÉRICAS
# ============================================================

# Esfera interior:
# delimita la cavidad de radio 5.0 cm

esfera_interna = openmc.Sphere(
    surface_id=1,
    r=5.0
)


# Esfera exterior:
# delimita la superficie externa de la capa de Fe-56.
#
# Se utiliza una frontera de vacío porque cualquier neutrón
# que atraviese esta superficie abandona el problema.

esfera_externa = openmc.Sphere(
    surface_id=2,
    r=5.1,
    boundary_type="vacuum"
)


# ============================================================
# 3. REGIONES
# ============================================================

# Interior de la esfera de radio 5.0 cm:
#
#     r < 5.0 cm

region_cavidad = -esfera_interna


# Región comprendida entre ambas esferas:
#
#     5.0 < r < 5.1 cm

region_fe = +esfera_interna & -esfera_externa


# ============================================================
# 4. CELDAS
# ============================================================

# Cavidad interior.
#
# No se especifica "fill", por lo que corresponde a una
# región de vacío.

celda_cavidad = openmc.Cell(
    cell_id=2,
    name="Cavidad",
    region=region_cavidad
)


# Cáscara de Fe-56.

celda_fe = openmc.Cell(
    cell_id=1,
    name="Cáscara de Fe-56",
    fill=fe56,
    region=region_fe
)


# ============================================================
# 5. GEOMETRÍA
# ============================================================

geometry = openmc.Geometry([
    celda_cavidad,
    celda_fe
])


# ============================================================
# 6. VISUALIZACIÓN
# ============================================================

celdas = geometry.get_all_cells()

fig = geometry.plot(
    basis="xy",
    origin=(0.0, 0.0, 0.0),
    width=(12.0, 12.0),
    pixels=(1200, 1200),
    color_by="cell",
    colors={
        celdas[1]: (0, 100, 200),      # Cáscara de Fe-56
        celdas[2]: (255, 255, 255)    # Cavidad
    },
    axis_units="cm"
)

fig.figure.savefig(
    "geometria_fe56.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig.figure)

# ============================================================
# 7. FUENTE PUNTUAL ISOTRÓPICA DE 1 MeV
# ============================================================

# ------------------------------------------------------------
# Distribución espacial
#
# Fuente puntual ubicada en el centro de la geometría:
#
#     (x, y, z) = (0, 0, 0) cm
# ------------------------------------------------------------

distribucion_espacial = openmc.stats.Point(
    (0.0, 0.0, 0.0)
)


# ------------------------------------------------------------
# Distribución angular
#
# La emisión es isotrópica, es decir, todas las direcciones
# tienen la misma probabilidad.
# ------------------------------------------------------------

distribucion_angular = openmc.stats.Isotropic()


# ------------------------------------------------------------
# Distribución de energía
#
# OpenMC utiliza eV para la energía de las partículas.
#
#     1 MeV = 1.0e6 eV
#
# Se utiliza una distribución discreta con una única energía
# y probabilidad igual a 1.
# ------------------------------------------------------------

distribucion_energia = openmc.stats.Discrete(
    [1.0e6],
    [1.0]
)


# ------------------------------------------------------------
# Construcción de la fuente
#
# Por defecto IndependentSource utiliza neutrones, pero se
# especifica explícitamente para mantener clara la definición.
# ------------------------------------------------------------

fuente = openmc.IndependentSource(
    space=distribucion_espacial,
    angle=distribucion_angular,
    energy=distribucion_energia,
    particle="neutron"
)

# ============================================================
# 8. SETTINGS
# ============================================================

settings = openmc.Settings()

# Cálculo con fuente externa fija
settings.run_mode = "fixed source"

# Fuente definida previamente
settings.source = fuente

# ------------------------------------------------------------
# Número de historias
#
# En OpenMC:
#
#     historias totales = batches x particles
#
# Se desean 100000 historias:
#
#     100 x 1000 = 100000
# ------------------------------------------------------------

settings.batches = 100
settings.particles = 1000


# ============================================================
# 9. TALLIES EN LA CÁSCARA DE Fe-56
# ============================================================

# ------------------------------------------------------------
# Filtro espacial
#
# Los tallies se restringen a la celda que contiene la
# cáscara de Fe-56.
# ------------------------------------------------------------

filtro_fe = openmc.CellFilter(celda_fe)


# ============================================================
# 9.1. TALLY DE FLUJO NEUTRÓNICO
# ============================================================

# ------------------------------------------------------------
# Crear el tally
# ------------------------------------------------------------

tally_flux = openmc.Tally(
    tally_id=1,
    name="Flujo en la cáscara de Fe-56"
)


# ------------------------------------------------------------
# Aplicar el filtro de celda
# ------------------------------------------------------------

tally_flux.filters = [filtro_fe]


# ------------------------------------------------------------
# Score
#
# "flux" calcula la longitud de trayectoria acumulada
# por partícula fuente dentro de la cáscara.
#
# Unidades: cm / partícula fuente.
# ------------------------------------------------------------

tally_flux.scores = ["flux"]


# ============================================================
# 9.2. TALLY DE ENERGÍA DE DAÑO
# ============================================================

# ------------------------------------------------------------
# Crear el tally
# ------------------------------------------------------------

tally_damage = openmc.Tally(
    tally_id=2,
    name="Energía de daño en la cáscara de Fe-56"
)


# ------------------------------------------------------------
# Aplicar el mismo filtro de celda
# ------------------------------------------------------------

tally_damage.filters = [filtro_fe]


# ------------------------------------------------------------
# Score
#
# "damage-energy" calcula la producción de energía de daño
# utilizando la sección eficaz correspondiente a MT=444.
#
# Unidades: eV / partícula fuente.
#
# El resultado representa la energía de daño integrada
# en toda la cáscara de Fe-56.
# ------------------------------------------------------------

tally_damage.scores = ["damage-energy"]

# ============================================================
# 10. GUARDAR LOS TALLIES
# ============================================================

tallies = openmc.Tallies([tally_flux, tally_damage])

# ============================================================
# 11. EXPORTAR LOS ARCHIVOS XML
# ============================================================

materials = openmc.Materials([fe56])

materials.export_to_xml()
geometry.export_to_xml()
settings.export_to_xml()
tallies.export_to_xml()

# ============================================================
# 12. EJECUTAR OPENMC
# ============================================================

openmc.run()


# ============================================================
# 13. LEER LOS RESULTADOS DE LOS TALLIES
# ============================================================

with openmc.StatePoint("statepoint.100.h5") as sp:

    # ========================================================
    # 13.1. TALLY DE FLUJO NEUTRÓNICO
    # ========================================================

    tally_resultado_flux = sp.get_tally(
        name="Flujo en la cáscara de Fe-56"
    )

    # Valor medio obtenido por el tally
    flujo = tally_resultado_flux.mean.item()

    # Desviación estándar estimada
    incertidumbre = tally_resultado_flux.std_dev.item()

    print("\nResultado del tally de flujo:")
    print(f"Media               = {flujo:.8e} cm / partícula fuente")
    print(f"Desviación estándar = {incertidumbre:.8e} cm / partícula fuente")


    # ========================================================
    # 13.2. TALLY DE ENERGÍA DE DAÑO
    # ========================================================

    tally_resultado_damage = sp.get_tally(
        name="Energía de daño en la cáscara de Fe-56"
    )

    # Valor medio obtenido por el tally
    energia_damage = tally_resultado_damage.mean.item()

    # Desviación estándar estimada
    incertidumbre_damage = tally_resultado_damage.std_dev.item()

    print("\nResultado del tally de energía de daño:")
    print(f"Media               = {energia_damage:.8e} eV / partícula fuente")
    print(f"Desviación estándar = {incertidumbre_damage:.8e} eV / partícula fuente")


# ============================================================
# 13.3. VOLUMEN DE LA CÁSCARA DE Fe-56
# ============================================================

# ------------------------------------------------------------
# Volumen analítico de la cáscara esférica de Fe-56
# ------------------------------------------------------------

volumen_fe = (
    (4.0 / 3.0)
    * math.pi
    * (5.1**3 - 5.0**3)
)


# ============================================================
# 13.4. NORMALIZACIÓN DEL TALLY DE FLUJO
# ============================================================

# ------------------------------------------------------------
# Normalización del tally de tracklength por el volumen
#
# Resultado:
#
#     cm / cm3 = cm^-2
#
# por partícula fuente.
# ------------------------------------------------------------

fluencia_media = flujo / volumen_fe
incertidumbre_fluencia = incertidumbre / volumen_fe


print("\nFluencia promedio en la cáscara de Fe-56:")
print(f"Media               = {fluencia_media:.8e} cm^-2 / partícula fuente")
print(f"Desviación estándar = {incertidumbre_fluencia:.8e} cm^-2 / partícula fuente")
