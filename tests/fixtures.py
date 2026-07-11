from prospectsift.extraction.html import parse_page
from prospectsift.models import ExtractedSite

SYNTHETIC_HTML = """
<html>
  <head><title>Example SaaS</title><meta name="description" content="Booking software for teams"></head>
  <body>
    <h1>Booking platform</h1>
    <p>Pricing, login, signup, subscriptions, payments, refunds and onboarding.</p>
    <p>Contact support by email. FAQ available.</p>
    <a href="/pricing">Pricing</a>
    <a href="/support">Support</a>
    <a href="https://external.example.net">External</a>
  </body>
</html>
"""


class FakeProvider:
    name = "fake"

    def extract(self, domain, config):
        return ExtractedSite(domain=domain, pages=[parse_page(f"https://{domain}", SYNTHETIC_HTML, "fake")], source="fake")
