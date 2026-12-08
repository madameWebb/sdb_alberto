import re
from urllib.parse import urlparse
import scrapy


class LibrouroSpider(scrapy.Spider):
    name = "librouro_es"
    allowed_domains = ["librouro.com", "www.librouro.com"]
    start_urls = [
        "https://www.librouro.com/libro/listado-mas-vendidos",
        "https://www.librouro.com/libro/listado-recomendados",
        "https://www.librouro.com/libro/listado-novedades",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1.5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "CLOSESPIDER_ITEMCOUNT": 90,
        "USER_AGENT": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "FEEDS": {
            "productos_librouro.json": {
                "format": "json",
                "encoding": "utf-8",
                "indent": 2,
                "overwrite": True,
            }
        },
    }

    @staticmethod
    def _categoria_desde_url(url: str) -> str:
        path = urlparse(url).path.strip("/")
        ultimo = path.split("/")[-1] if path else "general"
        return ultimo.replace("listado-", "").replace("-", " ").title()

    @staticmethod
    def _limpiar_texto(partes) -> str:
        texto = " ".join(p.strip() for p in partes if p and p.strip())
        return re.sub(r"\s+", " ", texto).strip()

    def parse(self, response):
        categoria = self._categoria_desde_url(response.url)

        # Buscamos nodos que contengan el símbolo € y tengan algo de texto de ficha
        candidatos = response.xpath(
            "//*[self::article or self::li or self::div][contains(., '€') and string-length(normalize-space(.)) < 600]"
        )

        vistos = set()
        for nodo in candidatos:
            # Evitamos contenedores padres que engloben a muchos productos a la vez
            hijos_con_euro = nodo.xpath(".//*[self::article or self::li or self::div][contains(., '€')]")
            if len(hijos_con_euro) > 2:
                continue

            texto_completo = self._limpiar_texto(nodo.xpath(".//text()").getall())
            m_precio = re.search(r"(\d{1,3}(?:[.,]\d{2})?)\s*€", texto_completo)
            if not m_precio:
                continue

            precio_raw = m_precio.group(0).strip()
            titulo = self._limpiar_texto(
                nodo.xpath(".//h1//text() | .//h2//text() | .//h3//text() | .//h4//text() | .//a[string-length(normalize-space(.)) > 3]//text()").getall()[:4]
            )
            if not titulo or len(titulo) < 3:
                continue

            clave = (categoria, titulo.lower(), precio_raw)
            if clave in vistos:
                continue
            vistos.add(clave)

            # Extraemos un parámetro secundario sencillo: longitud del título o formato si aparece
            formato = "Tapa blanda"
            if re.search(r"\btapa dura\b", texto_completo, re.I):
                formato = "Tapa dura"
            elif re.search(r"\bbolsillo\b", texto_completo, re.I):
                formato = "Bolsillo"
            elif re.search(r"\bcomic\b|\bcómic\b|\bmanga\b", texto_completo, re.I):
                formato = "Cómic/Manga"

            yield {
                "categoria": categoria,
                "titulo": titulo,
                "precio_raw": precio_raw,
                "formato": formato,
                "url_origen": response.url,
            }
