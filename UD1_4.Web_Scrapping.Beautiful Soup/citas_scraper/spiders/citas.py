import scrapy

class CitasSpider(scrapy.Spider):
    name = "citas"
    allowed_domains = ["quotes.toscrape.com"]
    start_urls = ["https://quotes.toscrape.com/"]

    def parse(self, response):
        for cita in response.css('div.quote'):
            # yield es una instrucción
            yield {
                'texto': cita.css('span.text::text').get(),
                'autor': cita.css('small.author::text').get(),
                'tags': cita.css('div.tags a.tag::text').getall()
            }

        next_page = response.css('li.next a::attr(href)').get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)