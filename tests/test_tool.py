"""The tool on made-up ground where the right answer is known. Nothing here uses the internet."""

import csv
import datetime as dt
import json
import threading

import numpy as np
import pytest
import requests

from site_clearance import cli, images, model, note, outline, tool

SURREY = "51.2, -0.1"
TODAY = "2026-12-25"


class Sky:
    """Images on the 10th and 25th of every month. ``site`` and ``land`` give the greenness on a date."""

    def __init__(self, site=lambda d: 80, land=lambda d: 80, where=SURREY, hectares=2.0, part=1.0, veiled=(), hidden=(), files=("red",)):
        self.site, self.land, self.part, self.veiled, self.hidden, self.files = site, land, part, veiled, hidden, files
        self.shape, self.kept, self.lock = outline.move(outline.read(where, hectares)[0], 4326, 32630), {}, threading.Lock()

    def search(self, lon, lat, start, end, cloud):
        days = [f"{y}-{m:02d}-{d}" for y in range(2018, 2027) for m in range(1, 13) for d in (10, 25)]
        return [{"id": d, "date": d, "cloud": 5.0, "tile": "30UXB", "epsg": 32630, "baseline": "05.00", "shift": 0, "corner": [600000, 5700000], "files": dict.fromkeys(self.files, "")} for d in days if start <= d <= end]

    def _inside(self, b):
        with self.lock:  # the tool reads images in several threads
            if tuple(b) not in self.kept:
                self.kept[tuple(b)] = self._mask(b)
            return self.kept[tuple(b)]

    def _mask(self, b):
        inside, _ = model.masks((round((b[3] - b[1]) / 10), round((b[2] - b[0]) / 10)), b[0], b[3], self.shape)
        k = np.flatnonzero(inside)
        out = np.zeros(inside.size, bool)
        out[k[: round(len(k) * self.part)]] = True
        return inside, out.reshape(inside.shape)

    def clear_view(self, v, b):
        inside, _ = self._inside(b)
        return np.full(inside.shape, not any(v["date"].startswith(h) for h in self.hidden))

    def greenness(self, v, b, clear):
        if v["date"] in self.veiled:
            return None
        _, gone = self._inside(b)
        g = np.where(gone, self.site(v["date"]), self.land(v["date"]))
        return np.where(clear, g, images.NO_VIEW).astype("u1")

    def read(self, v, name, b, metres, bands=1):
        return np.full((3, *self._inside(b)[0].shape), 90, "u1")


def ask(sky, applied=None, where=SURREY, hectares=2.0, **k):
    return tool.check(where, hectares, applied, today=TODAY, source=sky, **k)


GONE = ["2022-11-10", "2022-12-10"]
FAR = tool.settings()["margin_days"] + 1


def later(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(n)).isoformat()


def test_a_cleared_site_is_dated_and_measured():
    r = ask(Sky(lambda d: 80 if d < "2022-11-20" else 15, part=0.6), "2024-06-01")
    q = r["loss"]
    assert r["answer"] == "lasting loss" and q["first_season"] == q["largest_season"] == 2023 and [v["between"] for v in q["steps"]] == [GONE]
    assert q["share_of_site"] == pytest.approx(0.6, abs=0.01) and q["hectares"] == pytest.approx(1.2, abs=0.05) and r["checked"] == TODAY
    assert "loss of green cover on 60% of the site" in r["says"] and "steps" not in r["says"] and "between the images of 10 November 2022 and 10 December 2022" in r["says"]
    assert "So it looks to be after 30 January 2020." in r["says"] and "So it looks to be before the application of 1 June 2024." in r["says"]


@pytest.mark.parametrize("applied, words", [
    (later(GONE[0], -FAR), "So it looks to be after the application"), (later(GONE[1], FAR), "So it looks to be before the application"),
    ("20/11/2022", "lies between those two images, so this cannot say which side of it the loss was"), (later(GONE[0], 2 - FAR), "too close to say"), (later(GONE[1], FAR - 2), "too close to say")])
def test_the_application_date(applied, words):
    assert words in ask(Sky(lambda d: 80 if d < "2022-11-20" else 15), applied)["says"]


def test_thirty_january_2020():
    for gone, side in (("2019-10-01", "before"),("2020-01-15", "between the images"), ("2020-02-15", "too close"), ("2021-01-15", "after")):
        r = ask(Sky(lambda d: 80 if d < gone else 15))
        assert r["loss"]["steps"][0]["against_30_january_2020"] == side, gone


class Two(Sky):
    """A first part of the site goes in one winter and a second part in another."""

    def __init__(self, first, second, **k):
        super().__init__(**k)
        self.first, self.second = first, second

    def greenness(self, v, b, clear):
        inside, _ = self._inside(b)
        k, g = np.flatnonzero(inside), np.full(inside.size, 80, "u1")
        n = [round(len(k) * share) for share, day in (self.first, self.second)]
        if v["date"] > self.first[1]:
            g[k[: n[0]]] = 15
        if v["date"] > self.second[1]:
            g[k[n[0]: n[0] + n[1]]] = 15
        return g.reshape(inside.shape)


@pytest.mark.parametrize("share", [0.35, 0.22])
def test_the_first_loss_is_dated_and_not_only_the_largest(share):
    """The reviewer's site: a part gone by May 2021, more in 2024, application in June 2022. The first part comes first, also where it is too small to be a loss alone."""
    r = ask(Two((share, "2020-11-20"), (0.55, "2023-11-20"), files=("red", "visual")), "2022-06-01", pictures=True)
    q, says = r["loss"], r["says"]
    assert (q["first_season"], q["largest_season"]) == (2021, 2024) and [v["between"][0][:7] for v in q["steps"]] == ["2020-11", "2023-11"]
    assert q["share_of_site"] == pytest.approx(share + 0.55, abs=0.01) and f"green cover on {q['share_of_site']:.0%} of the site" in says
    assert "first seen in the growing season of 2021. It went in 2 steps:" in says and "The largest was in 2024." in says
    assert "Set against the application of 1 June 2022: the loss of 2021 looks to be before it; the loss of 2024 looks to be after it." in says
    assert "after the application" not in says
    assert [p["date"][:4] for p in r["pictures"]] == ["2020", "2024"]


def test_ground_that_fell_twice_is_counted_once():
    r = ask(Sky(lambda d: 88 if d < "2020-11-20" else 55 if d < "2023-11-20" else 15))
    q = r["loss"]
    assert [(v["season"], v["share_of_site"]) for v in q["steps"]] == [(2021, 1.0), (2024, 1.0)] and q["share_of_site"] == 1.0
    assert "only once in the total" in r["note"]


def test_a_crop_is_not_named_as_an_early_step():
    class Crop(Two):  # the first part is only a crop: in 2021 and 2022 it is green in May alone, and the image of the spring part is from April
        def greenness(self, v, b, clear):
            g = super().greenness(v, b, clear).ravel()
            k = np.flatnonzero(self._inside(b)[0])[: round(self.first[0] * self._inside(b)[0].sum())]
            g[k] = 20 if v["date"][:4] in ("2021", "2022") and v["date"][5:7] != "05" else 80
            return g.reshape(clear.shape)

    r = ask(Crop((0.2, "2020-11-20"), (0.55, "2023-11-20")))
    assert [v["season"] for v in r["loss"]["steps"]] == [2024]


def test_steps_that_cannot_be_placed():
    step = {"season": 2023, "between": None}
    for day, side in (("2020-12-31", "after"), ("2022-06-01", "not dated"), ("2023-10-01", "before")):
        assert tool._side(step, dt.date.fromisoformat(day), 0) == side
    steps = [{"season": 2021, "k": "before"}, {"season": 2022, "k": "too close"}, {"season": 2023, "k": "after"}, {"season": 2024, "k": "after"}]
    assert tool._timing(steps, "k", "that day", 0) == " Set against that day: the loss of 2021 looks to be before it; for the loss of 2022 this cannot say; the loss of 2023 and 2024 looks to be after it."


def test_what_is_not_a_loss():
    crops = lambda d: 80 if (d[5:7] in ("04", "05") if int(d[:4]) % 2 else d[5:7] in ("08", "09", "07")) else 20  # noqa: E731
    dry = lambda d: 25 if d[:4] == "2022" else 80  # noqa: E731
    for name, sky in {"unchanged": Sky(), "crops": Sky(crops), "a dry year here and around": Sky(dry, dry), "winter": Sky(lambda d: 80 if "04" <= d[5:7] <= "09" else 20)}.items():
        r = ask(sky)
        assert r["answer"] == "no lasting loss seen" and "from 2020 to 2025" in r["says"], name
        assert "can be missed" in r["says"]


def test_a_loss_on_a_small_share_is_said_but_not_called():
    r = ask(Sky(lambda d: 80 if d < "2022-11-20" else 15, part=0.15))
    assert r["answer"] == "no lasting loss seen" and "The most in one season was 15%, in 2023. That is too small a share" in r["says"]
    assert "The most in one season" not in ask(Sky())["says"]


class Steps(Sky):
    """A fifth of the site goes in each of three winters."""

    def __init__(self, share, **k):
        super().__init__(**k)
        self.share = share

    def greenness(self, v, b, clear):
        inside, _ = self._inside(b)
        k, g = np.flatnonzero(inside), np.full(inside.size, 80, "u1")
        g[k[: round(len(k) * self.share * sum(v["date"] > d for d in ("2021-11-20", "2022-11-20", "2023-11-20")))]] = 15
        return g.reshape(inside.shape)


def test_a_site_that_goes_in_steps_is_not_called_unchanged():
    r = ask(Steps(0.2))
    assert r["answer"] == "no lasting loss seen" and r["says"].startswith("Green cover on this site went down in smaller steps from 2020 to 2025. In no single season")
    r = ask(Steps(0.3, files=("red", "visual")), pictures=True)
    assert [v["season"] for v in r["loss"]["steps"]] == [2022, 2023, 2024] and r["loss"]["share_of_site"] == pytest.approx(0.9, abs=0.01) and [p["date"][:4] for p in r["pictures"]] == ["2021", "2024"]


def test_steps_are_seen_when_one_of_the_first_seasons_has_no_view():
    r = ask(Steps(0.2, hidden=("2019",)))
    assert r["says"].startswith("Green cover on this site went down in smaller steps") and any("or more in 2018 to 40% or less" in w for w in r["warnings"])


def test_a_loss_before_the_first_season_that_can_be_judged_is_pointed_out():
    r = ask(Sky(lambda d: 80 if d < "2018-11-20" else 15, part=0.5))
    assert "loss" not in r and any("was 100% in 2018 and 50% in 2019" in w for w in r["warnings"])


def test_a_loss_that_goes_on_in_the_latest_season():
    r = ask(Two((0.4, "2022-11-20"), (0.4, "2026-02-01")))
    assert r["loss"]["share_of_site"] == pytest.approx(0.4, abs=0.01) and any("In 2026, the latest season, 40% of the site" in w for w in r["warnings"])


def test_a_fall_that_came_back_is_a_note_and_not_a_loss():
    r = ask(Sky(lambda d: 20 if d[:4] == "2022" else 80))
    assert r["answer"] == "no lasting loss seen" and any("In 2022 much of the site was less green, and it had come back" in w for w in r["warnings"])


def test_a_second_look_finds_the_weeks_in_which_a_crop_was_green():
    def crop(d):  # from 2022 on, green in May and at no other time: the one image of the spring part is from April
        return 80 if d < "2022-01-01" or d[5:7] == "05" else 20

    r = ask(Sky(crop))
    assert r["answer"] == "no lasting loss seen" and any("For 2022 three images a year suggested a loss" in w for w in r["warnings"])


def test_the_latest_season_needs_another():
    r = ask(Sky(lambda d: 80 if d < "2026-02-01" else 15))
    assert r["answer"] == "fall in the latest season only" and "It takes another season" in r["says"] and "loss" not in r


def test_ground_that_stays_fairly_green_is_called_a_fall():
    r = ask(Sky(lambda d: 85 if d < "2022-11-20" else 55))
    assert "A lasting fall in green cover" in r["says"] and any("still fairly green afterwards (55" in w for w in r["warnings"])


def test_cannot_tell():
    assert "there was little to lose" in ask(Sky(lambda d: 15))["says"]
    r = ask(Sky(hidden=("2021", "2023")))
    assert r["answer"] == "cannot tell" and "2021, 2023" in r["says"]
    assert "There was no clear view" in ask(Sky(hidden=("20",)))["says"]
    r = ask(Sky(hectares=0.06), hectares=0.06)
    assert r["answer"] == "cannot tell" and "0.06 hectares" in r["says"] and "seasons" not in r
    for width, words in ((0.00012, "about 10 metres wide or less"), (0.000001, "too coarse")):
        strip = f"POLYGON((-0.1 51.2,-0.1 51.21,{-0.1 + width} 51.21,{-0.1 + width} 51.2,-0.1 51.2))"
        assert words in ask(Sky(), where=strip, hectares=None)["says"]
    pieces = "MULTIPOLYGON(" + ",".join(f"(({x} 51.2,{x} 51.20004,{x + .00006} 51.20004,{x + .00006} 51.2,{x} 51.2))" for x in np.arange(-0.1, -0.09, 0.00012)) + ")"
    assert "10 metres" in ask(Sky(), where=pieces, hectares=None)["says"]


def test_one_season_without_a_view_is_said():
    r = ask(Sky(hidden=("2021",)))
    assert r["answer"] == "no lasting loss seen" and any("Too few clear views in 2021" in w for w in r["warnings"])


def test_a_small_site_has_a_warning():
    r = ask(Sky(hectares=0.3), hectares=0.3)
    assert any("small site" in w for w in r["warnings"])
    assert not any("small site" in w for w in ask(Sky())["warnings"])


def test_a_veiled_image_is_not_used():
    bad = ("2022-11-10", "2022-12-10")
    r = ask(Sky(lambda d: 80 if d < "2022-11-20" else 15, veiled=bad))
    assert not set(bad) & set(r["loss"]["steps"][0]["between"])


@pytest.mark.parametrize("where, hectares, words", [
    ("51.48, -3.18", 2, "not in England"), ("55.95, -3.19", 2, "not in England"), ("50.2, -1.0", 2, "not in England"), ("48.85, 2.35", 2, "not in England|not a file"),
    (SURREY, 150, "takes up to 100"), (SURREY, None, "A point is not a site"), (SURREY, -1, "above nought"), ("PE13", 1, "not a file, an outline, a full postcode"),
    ("", None, "Give a site"), ("nowhere.geojson", None, "There is no file"), ("site.shp", None, "Save the outline as GeoJSON or KML"), ("LINESTRING(0 51,0 52)", None, "not a file"),
    ('{"type":"LineString","coordinates":[[0,51],[0,52]]}', None, "no closed outline"), ("{broken", None, "could not be read"), ("<kml></kml>", None, "no closed outline"),
])
def test_it_says_no_in_plain_words(where, hectares, words):
    with pytest.raises((outline.CannotAnswer), match=words):
        tool.check(where, hectares, today=TODAY, source=Sky())


def test_the_outline_of_england_can_be_cut_everywhere():
    land = outline.england()
    assert land.is_valid
    lon, lat = -3.60283, 50.53347  # on the Teign, where the simplified outline crosses itself
    square = outline.read(f"{lat}, {lon}", 4)[0]
    assert 0 < square.intersection(land).area <= square.area


def test_dates_it_refuses():
    for applied, words in (("2027-03-01", "in the future"), ("2018-05-01", "start in 2018"), ("soon", "not a date"), ("31/02/2024", "not a date")):
        with pytest.raises(outline.CannotAnswer, match=words):
            ask(Sky(), applied)


def test_outlines_in_every_form(tmp_path):
    ll = outline.read(SURREY, 2)[0]
    grid = outline.move(ll, 4326, 27700)
    e, n = grid.centroid.x, grid.centroid.y
    ring = " ".join(f"{x},{y},0" for x, y in ll.exterior.coords)
    hole = " ".join(f"{x},{y}" for x, y in outline.read(SURREY, 0.5)[0].exterior.coords)
    kml = f'<kml xmlns="http://www.opengis.net/kml/2.2"><Placemark><Polygon><outerBoundaryIs><LinearRing><coordinates>{ring}</coordinates></LinearRing></outerBoundaryIs><innerBoundaryIs><LinearRing><coordinates>{hole}</coordinates></LinearRing></innerBoundaryIs></Polygon></Placemark></kml>'
    (tmp_path / "a.kml").write_text(kml)
    from shapely.geometry import mapping

    feature = {"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::27700"}}, "features": [{"type": "Feature", "properties": {}, "geometry": mapping(grid)}]}
    (tmp_path / "b.geojson").write_text(json.dumps(feature), encoding="utf-8-sig")
    for site, size, want in ((str(tmp_path / "a.kml"), None, 1.5), (str(tmp_path / "b.geojson"), None, 2), (ll.wkt, None, 2), (json.dumps(mapping(ll)), None, 2), (f"{e:.0f}, {n:.0f}", 2, 2)):
        g, how = outline.read(site, size)
        assert outline.move(g, 4326, 27700).area / 1e4 == pytest.approx(want, rel=0.01), site[:40]
        assert g.centroid.distance(ll.centroid) < 1e-4
    assert "not the real outline" in how


def test_a_postcode_is_read_whole(monkeypatch):
    asked = []

    class Answer:
        status_code = 200

        def json(self):
            return {"result": {"longitude": 0.16, "latitude": 52.66}}

    monkeypatch.setattr(requests, "get", lambda url, timeout: asked.append(url) or Answer())
    outline.read("pe131aa", 1)
    assert asked == ["https://api.postcodes.io/postcodes/PE131AA"]
    monkeypatch.setattr(requests, "get", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError()))
    with pytest.raises(ConnectionError, match="postcode service did not answer"):
        outline.read("PE13 1AA", 1)


def test_the_brightness_shift_is_read_from_the_numbers():
    red, nir, clear = np.full((20, 20), 400, "u2"), np.full((20, 20), 2800, "u2"), np.ones((20, 20), bool)
    for add, label in ((0, 0), (0, 1000), (1000, 1000)):  # the label is wrong in the second
        got = images.greenness({"shift": label}, None, clear, lambda v, name, b, m, add=add: (red if name == "red" else nir) + add)
        assert (got == 75).all(), (add, label)
    assert images.greenness({"shift": 0}, None, clear, lambda *a: red + 700) is None  # a veil of cloud
    assert images.greenness({"shift": 0}, None, clear, lambda *a: red * 0) is None
    hidden = clear.copy()
    hidden[0] = False
    assert (images.greenness({"shift": 0}, None, hidden, lambda v, name, b, m: red if name == "red" else nir)[0] == images.NO_VIEW).all()


def test_the_service_that_does_not_answer(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError()))
    with pytest.raises(images.NoAnswer, match="search did not answer"):
        tool.check(SURREY, 2, today=TODAY)


def test_a_day_that_is_there_twice_is_used_once(monkeypatch):
    def feature(i, base, applied, how="https://x/{}/{}.tif"):
        a = {k: {"href": how.format(i, k)} for k in ("red", "nir", "scl", "visual")}
        a["red"]["proj:transform"] = [10, 0, 600000, 0, -10, 5700000]
        return {"id": i, "assets": a, "properties": {"datetime": "2022-06-01T11:00:00Z", "eo:cloud_cover": 3, "grid:code": "MGRS-30UXB", "s2:processing_baseline": base, "earthsearch:boa_offset_applied": applied, "proj:epsg": 32630}}

    class Page:
        def raise_for_status(self):
            pass

        def json(self):
            return {"features": [feature("old", "04.00", False), feature("new", "05.10", True), feature("closed", "05.11", True, "s3://x/{}/{}.jp2")], "links": []}

    monkeypatch.setattr(requests, "post", lambda *a, **k: Page())
    got = images.search(-0.1, 51.2, "2022-06-01", "2022-06-01")
    assert [(v["id"], v["shift"], v["tile"]) for v in got] == [("new", 0, "30UXB")]


def test_the_steps_of_the_model():
    days = ["2020-04-10", "2020-06-10", "2020-08-10"]
    g = np.array([[[10, 80, 255]], [[60, 70, 255]], [[20, 90, 50]]], "u1")
    assert np.array_equal(model.seasons(g, days, [2020])[0], [[60, 90, np.nan]], equal_nan=True)  # one view is not enough
    assert model.pick(days + ["2020-04-20"], [0.85, 1, 0.5, 1], [0, 0, 0, 40]) == [3, 1]  # the clear one, and never one half hidden
    assert model.when(g, days, np.ones((1, 3), bool), np.ones((1, 3), bool), 2021) is None


def test_the_page_and_the_spreadsheet(tmp_path, monkeypatch, capsys):
    pytest.importorskip("PIL")
    r = ask(Sky(lambda d: 80 if d < "2022-11-20" else 15, files=("red", "visual")), pictures=True)
    assert [p["date"][:4] for p in r["pictures"]] == ["2022", "2023"]
    text = note.page(r)
    assert text.count("data:image/png") == 2 and "cannot say who did it" in text and r["says"] in text and "needs another season" in text and "Checked on 25 December 2026" in text
    monkeypatch.setattr(cli, "check", lambda *a, **k: dict(r))
    assert cli.main(["check", SURREY, "--hectares", "2", "--csv", str(tmp_path / "s.csv"), "--note", str(tmp_path / "n.html")]) == 0
    rows = list(csv.DictReader((tmp_path / "s.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 9 and all(v["caution"] == tool.NOTE and v["answer"] == r["says"] and v["checked_on"] == TODAY and v["how_good"] == r["how_good"] and v["notes"] == " ".join(r["warnings"]) for v in rows)
    out = capsys.readouterr().out
    assert "Still gone a season later" in out and "Checked on 25 December 2026" in out
    assert cli.main(["check", SURREY, "--csv", str(tmp_path / "no such folder" / "s.csv")]) == 3
    assert "could not be written" in capsys.readouterr().err
    note.write_csv(ask(Sky(hectares=0.06), hectares=0.06), tmp_path / "none.csv")
    assert tool.NOTE in (tmp_path / "none.csv").read_text(encoding="utf-8-sig")


def test_the_command_line_says_why_not(capsys):
    assert cli.main(["check", "51.48, -3.18", "--hectares", "2"]) == 2
    assert "not in England" in capsys.readouterr().err


def test_the_assistant_gets_the_reason():
    pytest.importorskip("mcp")
    from mcp.server.mcpserver.exceptions import ToolError

    from site_clearance import mcp_server

    with pytest.raises(ToolError, match="not in England"):
        mcp_server.check_site("51.48, -3.18", 2)


def test_no_word_of_blame():
    texts = [tool.NOTE, tool.LAW, tool.how_good()["words"]] + [ask(s)["says"] for s in (Sky(), Sky(lambda d: 80 if d < "2022-11-20" else 15))]
    for t in texts:
        for w in ("offence", "illegal", "unlawful", "breach", "guilty", "deliberate", "evidence of clearance"):
            assert w not in t.lower(), (w, t)
