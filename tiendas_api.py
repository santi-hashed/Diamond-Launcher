import requests


def obtener_juegos_gratis_epic():
  """Consulta la API oficial de Epic Games para obtener los juegos gratis de esta semana."""
  url = "https://epicgames.com"
  gratis = []
  try:
    res = requests.get(url, timeout=8).json()
    elementos = (
        res.get("data", {})
        .get("Catalog", {})
        .get("searchStore", {})
        .get("elements", [])
    )
    for item in elementos:
      promos = item.get("promotions")
      if not promos:
        continue
      ofertas_activas = promos.get("promotionalOffers", [])
      if ofertas_activas:
        titulo = item.get("title", "Juego Gratis")
        slug = item.get("productSlug") or item.get("urlSlug", "")
        imagen = ""
        for img in item.get("keyImages", []):
          if img.get("type") in ["OfferImageWide", "Thumbnail"]:
            imagen = img.get("url", "")
            break
        gratis.append({
            "titulo": titulo,
            "imagen": imagen,
            "url": (
                f"https://epicgames.com{slug}"
                if slug
                else "https://epicgames.com"
            ),
        })
  except Exception:
    pass
  return gratis
