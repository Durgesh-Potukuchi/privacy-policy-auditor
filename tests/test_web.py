from auditor.web import html_to_policy_text, html_to_interface_strings, find_privacy_links


def test_html_to_policy_text():
    html = ("<html><head><title>Privacy</title><script>var x=1;</script></head><body><nav>Home</nav>"
            "<h2>Data we collect</h2><p>We collect your <a href='#'>email address</a> when you sign up.</p>"
            "<ul><li>We keep logs for 30 days.</li></ul><footer>Copyright</footer></body></html>")
    title, text = html_to_policy_text(html)
    assert title == "Privacy"
    assert "We collect your email address when you sign up." in text
    assert "var x" not in text and "Copyright" not in text


def test_interface_strings_are_deduplicated():
    html = "<body><button>Buy now</button><span>Only 3 left!</span><span>Only 3 left!</span></body>"
    assert html_to_interface_strings(html) == ["Buy now", "Only 3 left!"]


def test_privacy_links():
    html = "<body><a href='/legal/privacy'>Privacy Policy</a><a href='/about'>About</a></body>"
    assert find_privacy_links(html, "https://shop.example.com/home") == ["https://shop.example.com/legal/privacy"]
