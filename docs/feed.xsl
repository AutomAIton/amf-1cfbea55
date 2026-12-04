<?xml version="1.0" encoding="utf-8"?>
<!-- Renders feed.xml as a readable page when someone opens the feed link in a browser. Podcast apps ignore it. -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
                xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
                xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <xsl:output method="html" encoding="utf-8" doctype-system="about:legacy-compat"/>
  <xsl:template match="/rss/channel">
    <html lang="en">
      <head>
        <meta charset="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <title><xsl:value-of select="title"/> feed</title>
        <style>
          :root { --bg:#faf8f5; --fg:#1d1d1f; --muted:#5c5c66; --card:#ffffff; --line:#e4e0da; --accent:#b4461e; }
          @media (prefers-color-scheme: dark) {
            :root { --bg:#141416; --fg:#ececef; --muted:#a3a3ad; --card:#1d1d21; --line:#2e2e34; --accent:#f08a5d; }
          }
          * { box-sizing: border-box; }
          body { margin:0; background:var(--bg); color:var(--fg); font:16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
          main { max-width:720px; margin:0 auto; padding:24px 16px 48px; }
          header { display:flex; gap:16px; align-items:center; }
          header img { width:96px; height:96px; border-radius:12px; flex:none; }
          h1 { margin:0; font-size:1.6rem; }
          .note { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin:20px 0; }
          .note a, a { color:var(--accent); }
          .muted { color:var(--muted); font-size:.92rem; }
          article { border-top:1px solid var(--line); padding:18px 0; }
          article h2 { font-size:1.1rem; margin:0 0 4px; }
          audio { width:100%; margin:10px 0; }
          ul { padding-left:20px; }
        </style>
      </head>
      <body>
        <main>
          <header>
            <img src="{itunes:image/@href}" alt=""/>
            <div>
              <h1><xsl:value-of select="title"/></h1>
              <p class="muted"><xsl:value-of select="description"/></p>
            </div>
          </header>
          <div class="note">
            This is the podcast feed. To listen and follow on any phone or browser, open the
            <a href="./">AI Morning page</a>, or paste this page's address into your podcast app.
          </div>
          <xsl:for-each select="item">
            <article>
              <h2><xsl:value-of select="title"/></h2>
              <div class="muted"><xsl:value-of select="pubDate"/></div>
              <audio controls="controls" preload="none" src="{enclosure/@url}"></audio>
              <div><xsl:value-of select="content:encoded" disable-output-escaping="yes"/></div>
            </article>
          </xsl:for-each>
        </main>
      </body>
    </html>
  </xsl:template>
</xsl:stylesheet>
