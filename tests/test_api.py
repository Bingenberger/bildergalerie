"""JSON-API v1: Vertrag für die Grundschultafel, inklusive Negativfälle."""
from conftest import add_image, create_user, login


def test_list_returns_contract_fields_newest_first(app, client):
    first, _ = add_image(app, "Birne", tags=("birne", "obst"), style="bleistift", description="Eine Birne")
    second, filename = add_image(app, "Apfel")
    body = client.get("/api/v1/images").get_json()
    assert [item["id"] for item in body["items"]] == [second, first]
    item = body["items"][0]
    stem = filename.rsplit(".", 1)[0]
    assert item == {
        "id": second, "description": "Ein Apfel auf einem Tisch", "tags": ["apfel", "obst"], "style": "aquarell",
        "width": 64, "height": 48, "thumbnail_url": f"/media/thumbnails/{stem}.webp",
        "display_url": f"/media/display/{stem}.webp", "license": app.config["LICENSE_NOTE"],
    }
    assert (body["page"], body["per_page"], body["total"], body["total_pages"]) == (1, 24, 2, 1)


def test_search_covers_description_tags_and_style_case_insensitive(app, client):
    apple, _ = add_image(app, "Apfel", tags=("apfel",), style="aquarell", description="Roter Apfel")
    pear, _ = add_image(app, "Birne", tags=("birne",), style="bleistift", description="Grüne Birne")
    bear, _ = add_image(app, "Baer", tags=("bär",), style="comic", description="Ein Tier")
    ids = lambda q: [i["id"] for i in client.get("/api/v1/images", query_string={"q": q}).get_json()["items"]]
    assert ids("ROTER") == [apple]          # Beschreibung
    assert ids("Birne") == [pear]           # Schlagwort und Beschreibung, keine Doppelten
    assert ids("BLEISTIFT") == [pear]       # Stil
    assert ids("BÄR") == [bear]             # Umlaute ohne Groß-/Kleinschreibung
    assert ids("%") == [] and ids("_") == []  # Platzhalter werden wörtlich genommen


def test_tags_and_style_filter_combine(app, client):
    both, _ = add_image(app, "A", tags=("apfel", "obst"), style="aquarell")
    add_image(app, "B", tags=("apfel",), style="aquarell")
    add_image(app, "C", tags=("apfel", "obst"), style="comic")
    query = {"tags": "apfel,obst", "style": "Aquarell"}
    assert [i["id"] for i in client.get("/api/v1/images", query_string=query).get_json()["items"]] == [both]


def test_pagination_is_stable_and_bounded(app, client):
    ids = [add_image(app, f"Bild{n}", files=False)[0] for n in range(5)]
    page1 = client.get("/api/v1/images?per_page=2&page=1").get_json()
    page3 = client.get("/api/v1/images?per_page=2&page=3").get_json()
    assert [i["id"] for i in page1["items"]] == ids[::-1][:2]
    assert [i["id"] for i in page3["items"]] == [ids[0]]
    assert page1["total_pages"] == 3
    assert client.get("/api/v1/images?per_page=500").get_json()["per_page"] == 60
    assert client.get("/api/v1/images?page=x").status_code == 400
    assert client.get("/api/v1/images", query_string={"q": "x" * 101}).status_code == 400
    assert client.get("/api/v1/images", query_string={"tags": ",".join(f"t{n}" for n in range(11))}).status_code == 400


def test_unreviewed_images_never_appear(app, client):
    hidden, filename = add_image(app, "Geheim", reviewed=False, tags=("geheim",))
    stem = filename.rsplit(".", 1)[0]
    assert client.get("/api/v1/images?q=geheim").get_json()["total"] == 0
    assert client.get(f"/api/v1/images/{hidden}").status_code == 404
    assert client.get("/api/v1/tags?q=geh").get_json()["tags"] == []
    for path in (f"/media/thumbnails/{stem}.webp", f"/media/display/{stem}.webp", f"/download/{filename}",
                 f"/static/display/{stem}.webp"):
        assert client.get(path).status_code == 404, path
    # Angemeldet sieht die Redaktion das Bild zur Prüfung, die API bleibt trotzdem bei freigegebenen
    create_user(app)
    login(client)
    assert client.get(f"/media/thumbnails/{stem}.webp").status_code == 200
    assert client.get("/api/v1/images?q=geheim").get_json()["total"] == 0


def test_single_image_and_unknown_endpoints(app, client):
    image_id, _ = add_image(app)
    assert client.get(f"/api/v1/images/{image_id}").get_json()["id"] == image_id
    assert client.get("/api/v1/images/999999").status_code == 404
    assert client.get("/api/v1/nichts").status_code == 404


def test_tags_endpoint_counts_reviewed_images_by_prefix(app, client):
    add_image(app, "A", tags=("apfel", "obst"))
    add_image(app, "B", tags=("apfel",))
    add_image(app, "C", tags=("apfelbaum",), reviewed=False)
    assert client.get("/api/v1/tags?q=APF").get_json() == {"tags": [{"name": "apfel", "count": 2}]}
    assert {t["name"] for t in client.get("/api/v1/tags").get_json()["tags"]} == {"apfel", "obst"}
    assert client.get("/api/v1/tags", query_string={"q": "x" * 51}).status_code == 400


def test_media_has_type_cache_and_nosniff(app, client):
    _, filename = add_image(app)
    stem = filename.rsplit(".", 1)[0]
    response = client.get(f"/media/display/{stem}.webp")
    assert response.status_code == 200
    assert response.mimetype == "image/webp"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "public, max-age=86400"
    # frühere Adresse bleibt gültig
    assert client.get(f"/static/thumbnails/{stem}.webp").status_code == 200
    original = client.get(f"/download/{filename}")
    assert original.status_code == 200 and original.mimetype == "image/png"
    assert "attachment" in original.headers["Content-Disposition"]


def test_media_rejects_traversal_and_foreign_files(app, client):
    _, filename = add_image(app)
    (app.config["MEDIA_DIR"] / "secret.webp").write_bytes(b"x")
    (app.config["MEDIA_DIR"] / "db.webp").write_bytes(b"x")
    for path in ("/media/display/..%2Fsecret.webp", "/media/display/../secret.webp", "/media/uploads/" + filename,
                 "/media/display/%2e%2e%2fsecret.webp", "/media/thumbnails/.hidden.webp",
                 "/media/display/nicht-vorhanden.webp", "/media/display/" + filename.replace(".png", ".svg"),
                 "/media/display/secret.webp", "/download/..%2F..%2Fdb%2Fgallery.db"):
        assert client.get(path).status_code == 404, path


def test_public_api_and_media_allow_browser_reads(app, client):
    """Öffentliche Galerie: API und Bilder sind auch aus dem Browser lesbar (CORS, ohne Anmeldedaten)."""
    _, filename = add_image(app)
    stem = filename.rsplit(".", 1)[0]
    origin = {"Origin": "null"}
    for path in ("/api/v1/images", "/api/v1/tags", f"/media/thumbnails/{stem}.webp", f"/media/display/{stem}.webp"):
        response = client.get(path, headers=origin)
        assert response.status_code == 200, path
        assert response.headers["Access-Control-Allow-Origin"] == "*", path
        assert "Access-Control-Allow-Credentials" not in response.headers, path
    # Oberfläche, Downloads der Originale und schreibende Endpunkte bleiben ohne Freigabe
    for path in ("/", "/license", f"/download/{filename}"):
        assert "Access-Control-Allow-Origin" not in client.get(path, headers=origin).headers, path


def test_no_browser_reads_for_logged_in_users_or_private_gallery(app, client, make_app):
    _, filename = add_image(app)
    create_user(app)
    login(client)
    assert "Access-Control-Allow-Origin" not in client.get("/api/v1/images", headers={"Origin": "null"}).headers
    private = make_app(PUBLIC=False, API_TOKEN="t" * 43)
    response = private.test_client().get("/api/v1/images", headers={"Origin": "null",
                                                                    "Authorization": "Bearer " + "t" * 43})
    assert response.status_code == 200
    assert "Access-Control-Allow-Origin" not in response.headers
