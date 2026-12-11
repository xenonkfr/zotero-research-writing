"""Tests for scripts/check_citations.py. Run from the repo root: python -m unittest"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE.parent / "scripts" / "check_citations.py"
OLD = HERE / "fixtures" / "check_citations_v010.py"
FIX = HERE / "fixtures"

BIB = "@article{a, title={A}}\n@article{b, title={B}}\n@article{c, title={C}}\n"


def run(script, *args, cwd=None):
    p = subprocess.run([sys.executable, str(script), *args], capture_output=True, cwd=cwd)
    return p.returncode, p.stdout, p.stderr


def lines(out):
    return out.decode("utf-8").replace("\r\n", "\n").splitlines()


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def project(self, files, cfg=None):
        """Temp project with bib/refs.bib (keys a, b, c), the given files and a config."""
        cfg = {"docs": [], "bibs": ["refs.bib"], **(cfg or {})}
        (self.tmp / "refs.bib").write_text(BIB, encoding="utf-8")
        (self.tmp / "research.config.json").write_text(json.dumps(cfg), encoding="utf-8")
        for rel, text in files.items():
            p = self.tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return self.tmp

    def tex(self, text, **cfg):
        self.project({"main.tex": text}, {"tex": ["main.tex"], **cfg})
        code, out, err = run(NEW, "--root", str(self.tmp))
        self.assertNotIn(b"Traceback", err)
        return code, lines(out)


class ByteIdentity(Tmp):
    def same(self, root):
        old, new = run(OLD, "--root", str(root)), run(NEW, "--root", str(root))
        self.assertEqual(old[0], new[0])
        self.assertEqual(old[1], new[1])
        return new

    def test_scaffold_identical_and_expected(self):
        _, out, _ = self.same(FIX / "v010_scaffold")
        exp = (FIX / "v010_scaffold.expected").read_bytes()
        self.assertEqual(out.replace(b"\r\n", b"\n"), exp.replace(b"\r\n", b"\n"))

    def test_md_project_identical(self):
        code, out, _ = self.same(FIX / "md_project")
        text = out.decode("utf-8")
        self.assertEqual(code, 1)
        for s in ["unknown key [@ghost2000]", "link without [@key]", "does not match eprint of park2018arxiv",
                  "differs from the URL in lee2019agents", "✓ claim with no [@key]", "never cited: nguyen2021unused",
                  "plan.md:6: lee2019agents"]:
            self.assertIn(s, text)

    def test_extra_keys_ignored(self):
        root = self.tmp / "md"
        shutil.copytree(FIX / "md_project", root)
        cfgp = root / "research.config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg.update({"plan": "plan.md", "results": "results/", "paper": {"title": "x"}, "tex": []})
        cfgp.write_text(json.dumps(cfg), encoding="utf-8")
        (root / "results").mkdir()  # a results path that exists adds no output
        old = run(OLD, "--root", str(FIX / "md_project"))
        new = run(NEW, "--root", str(root))
        self.assertEqual((old[0], old[1]), (new[0], new[1]))

    def test_strict_false_identical(self):
        root = self.tmp / "md"
        shutil.copytree(FIX / "md_project", root)
        cfgp = root / "research.config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg["strict"] = False
        cfgp.write_text(json.dumps(cfg), encoding="utf-8")
        old = run(OLD, "--root", str(FIX / "md_project"))
        new = run(NEW, "--root", str(root))
        self.assertEqual((old[0], old[1]), (new[0], new[1]))


class TexFixture(unittest.TestCase):
    def test_pass(self):
        code, out, err = run(NEW, "--root", str(FIX / "tex_project"))
        self.assertEqual(code, 0)
        self.assertEqual(lines(out), [
            "bib entries: 4 (references.bib)",
            "tex files: main.tex, sections/related.tex",
            "INFO  0 citations have no location yet (backlog):",
            "INFO  0 bib entries never cited: -",
            "RESULT: PASS"])
        self.assertEqual(err, b"")


class TexRules(Tmp):
    def test_unknown_key(self):
        code, out = self.tex("\\citep{zzz}\n")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  main.tex:1: unknown key \\citep{zzz}", out)
        self.assertEqual(out[-1], "RESULT: FAIL")
        self.assertNotIn("      main.tex:1: zzz", out)  # unknown keys are not backlog

    def test_todo_cite(self):
        code, out = self.tex("Text. % TODO cite: Smith (Exact Title)\n")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  main.tex:1: TODO cite marker: Smith (Exact Title)", out)
        # case-insensitive, and not triggered by text that is not a comment
        code, out = self.tex("100\\% todo cite later\n")
        self.assertNotIn("FAIL", " ".join(out))

    def test_unlocated_backlog_exit_0(self):
        code, out = self.tex("See \\cite{a}.\n")
        self.assertEqual(code, 0)
        self.assertIn("INFO  1 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:1: a", out)
        self.assertEqual(out[-1], "RESULT: PASS")

    def test_strict(self):
        code, out = self.tex("See \\cite{a}.\n", strict=True)
        self.assertEqual(code, 1)
        self.assertIn("       main.tex:1: a", out)
        self.assertIn("FAIL  main.tex:1: a: citation has no location (strict)", out)

    def test_strict_markdown_too(self):
        self.project({"plan.md": "Claim [@a]\n"}, {"docs": ["plan.md"], "strict": True})
        code, out, _ = run(NEW, "--root", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  plan.md:1: a: citation has no location (strict)", lines(out))

    def test_nocite_star_marks_all_used(self):
        code, out = self.tex("\\nocite{*}\n")
        self.assertEqual(code, 0)
        self.assertIn("INFO  0 bib entries never cited: -", out)
        self.assertIn("INFO  0 citations have no location yet (backlog):", out)

    def test_nocite_unknown_key(self):
        code, out = self.tex("\\nocite{a, zzz}\n")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  main.tex:1: unknown key \\nocite{zzz}", out)
        self.assertIn("INFO  2 bib entries never cited: b, c", out)

    def test_multi_key_one_located(self):
        code, out = self.tex("\\cite{a,b} % [@a, Sec. 1]\n")
        self.assertEqual(code, 0)
        self.assertIn("INFO  1 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:1: b", out)
        self.assertNotIn("       main.tex:1: a", out)

    def test_multi_key_with_optional_arg_not_located(self):
        code, out = self.tex("\\cite[p. 3]{a,b}\n")
        self.assertIn("INFO  2 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:1: a", out)
        self.assertIn("       main.tex:1: b", out)

    def test_single_key_optional_arg(self):
        code, out = self.tex("\\cite[p. 3]{a} \\cite[]{b}\n")
        self.assertIn("INFO  1 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:1: b", out)

    def test_natbib_pre_post(self):
        code, out = self.tex("\\citep[see][p. 3]{a}\n\\citep[see][]{b}\n\\citep[see]{c}\n")
        # a single [..] is the location, so line 3 counts as located
        self.assertIn("INFO  1 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:2: b", out)
        self.assertNotIn("       main.tex:1: a", out)

    def test_comment_block_above(self):
        code, out = self.tex("% [@a, Sec. 1]\n\\cite{a}\n")
        self.assertIn("INFO  0 citations have no location yet (backlog):", out)
        code, out = self.tex("% unrelated note\n% [@a, Sec. 1]\n\\cite{a}\n")
        self.assertIn("INFO  0 citations have no location yet (backlog):", out)

    def test_comment_block_above_separated_by_blank_line(self):
        code, out = self.tex("% [@a, Sec. 1]\n\n\\cite{a}\n")
        self.assertIn("INFO  1 citations have no location yet (backlog):", out)
        self.assertIn("       main.tex:3: a", out)
        # a code line between also breaks the block
        code, out = self.tex("% [@a, Sec. 1]\ntext\n\\cite{a}\n")
        self.assertIn("       main.tex:3: a", out)

    def test_comment_with_empty_location_not_located(self):
        code, out = self.tex("\\cite{a} % [@a]\n")
        self.assertIn("       main.tex:1: a", out)

    def test_wrapped_cite_line_is_start_line(self):
        code, out = self.tex("x\n\\cite{a,\n  zzz}\n")
        self.assertIn("FAIL  main.tex:2: unknown key \\cite{zzz}", out)
        self.assertIn("       main.tex:2: a", out)

    def test_wrapped_cite_comment_on_spanned_line(self):
        code, out = self.tex("\\cite{a,\n b} % [@a, 1; @b, 2]\n")
        self.assertIn("INFO  0 citations have no location yet (backlog):", out)

    def test_commented_cite_ignored(self):
        code, out = self.tex("% \\cite{ghost}\nText %\\cite{ghost2}\n")
        self.assertEqual(code, 0)
        self.assertNotIn("ghost", " ".join(out))

    def test_escaped_percent(self):
        code, out = self.tex("50\\% of cases \\cite{zzz}\n")
        self.assertIn("FAIL  main.tex:1: unknown key \\cite{zzz}", out)
        # \\% is a linebreak followed by a comment
        code, out = self.tex("x \\\\% \\cite{zzz}\n")
        self.assertEqual(code, 0)
        self.assertNotIn("zzz", " ".join(out))

    def test_citeyear_and_citealp_not_cites(self):
        code, out = self.tex("\\citeyear{zzz} \\citealp{zzz} \\citenum{zzz} \\citetext{zzz}\n")
        self.assertEqual(code, 0)
        self.assertNotIn("FAIL", " ".join(out))

    def test_cite_family(self):
        code, out = self.tex("\\cite*{x1} \\citep{x2} \\citet{x3} \\citeauthor{x4} \\nocite{x5}\n")
        for k, c in zip("12345", ["cite", "citep", "citet", "citeauthor", "nocite"]):
            self.assertIn(f"FAIL  main.tex:1: unknown key \\{c}{{x{k}}}", out)

    def test_empty_keys_ignored(self):
        code, out = self.tex("\\cite{ a , ,b } % [@a, 1; @b, 2]\n")
        self.assertEqual(code, 0)

    def test_tex_files_line(self):
        code, out = self.tex("\\input{sec/one}\n")
        self.assertEqual(out[0].split(" ")[0], "bib")
        self.assertEqual(out[1], "tex files: main.tex")  # target missing, so only main.tex
        self.project({"main.tex": "\\input{sec/one}\n", "sec/one.tex": "x\n"}, {"tex": ["main.tex"]})
        _, o, _ = run(NEW, "--root", str(self.tmp))
        self.assertEqual(lines(o)[1], "tex files: main.tex, sec/one.tex")

    def test_missing_tex_file(self):
        self.project({}, {"tex": ["nope.tex"]})
        code, out, err = run(NEW, "--root", str(self.tmp))
        out = lines(out)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  nope.tex: tex missing", out)
        self.assertIn("tex files: -", out)

    def test_missing_input_is_warn(self):
        code, out = self.tex("a\n\\input{gen/table} % \\input{commented}\n\\include{other.tex}\n")
        self.assertEqual(code, 0)
        self.assertIn("WARN  main.tex:2: \\input target not found: gen/table", out)
        self.assertIn("WARN  main.tex:3: \\input target not found: other.tex", out)
        self.assertNotIn("commented", " ".join(out))

    def test_input_resolution_root_then_including_dir(self):
        self.project({
            "main.tex": "\\input{sec/one}\n\\input{shared}\n",
            "sec/one.tex": "\\input{two}\n\\cite{zzz}\n",   # sec/two.tex: relative to the including file
            "sec/two.tex": "\\cite{yyy}\n",
            "shared.tex": "\\cite{xxx}\n",
        }, {"tex": ["main.tex"]})
        code, out, _ = run(NEW, "--root", str(self.tmp))
        out = lines(out)
        self.assertEqual(code, 1)
        self.assertEqual(out[1], "tex files: main.tex, sec/one.tex, sec/two.tex, shared.tex")
        self.assertIn("FAIL  sec/one.tex:2: unknown key \\cite{zzz}", out)
        self.assertIn("FAIL  sec/two.tex:1: unknown key \\cite{yyy}", out)
        self.assertIn("FAIL  shared.tex:1: unknown key \\cite{xxx}", out)

    def test_input_cycle(self):
        self.project({"main.tex": "\\input{x}\n\\cite{zzz}\n", "x.tex": "\\input{main}\n\\include{x}\n"},
                     {"tex": ["main.tex", "x.tex"]})
        p = subprocess.run([sys.executable, str(NEW), "--root", str(self.tmp)], capture_output=True, timeout=30)
        out = lines(p.stdout)
        self.assertEqual(out[1], "tex files: main.tex, x.tex")
        self.assertEqual(sum(1 for l in out if "unknown key" in l), 1)  # scanned once

    def test_indented_bib_entries(self):
        self.project({"main.tex": "\\cite{ind1}\n"}, {"tex": ["main.tex"], "bibs": ["i.bib"]})
        (self.tmp / "i.bib").write_text(
            "  @Article {ind1 ,\n title={x}\n}\n\t@misc{ind2,\n title={y}}\n@STRING{s = \"v\"}\n"
            "@Comment{foo,}\n@preamble{\"p\"}\n", encoding="utf-8")
        code, out, _ = run(NEW, "--root", str(self.tmp))
        out = lines(out)
        self.assertEqual(out[0], "bib entries: 2 (i.bib)")
        self.assertIn("INFO  1 bib entries never cited: ind2", out)
        self.assertNotIn("FAIL", " ".join(out))


class CommandLineAndConfig(Tmp):
    def test_root_last_argument(self):
        code, out, err = run(NEW, "--root", cwd=str(self.tmp))
        self.assertEqual(code, 2)
        self.assertEqual(lines(out), ["FAIL  --root needs a directory", "RESULT: FAIL"])
        self.assertNotIn(b"Traceback", err)

    def test_invalid_json(self):
        (self.tmp / "research.config.json").write_text('{\n  "docs": [,\n}', encoding="utf-8")
        code, out, err = run(NEW, "--root", str(self.tmp))
        out = lines(out)
        self.assertEqual(code, 1)
        self.assertNotIn(b"Traceback", err)
        self.assertEqual(err, b"")
        self.assertTrue(out[0].startswith("FAIL  research.config.json is not valid JSON: "), out)
        self.assertRegex(out[0], r"\(line 2, column \d+\)$")
        self.assertEqual(out[1], "RESULT: FAIL")
        self.assertEqual(len(out), 2)

    def test_config_not_an_object(self):
        (self.tmp / "research.config.json").write_text('["plan.md"]', encoding="utf-8")
        code, out, err = run(NEW, "--root", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertNotIn(b"Traceback", err)
        self.assertEqual(lines(out), ["FAIL  research.config.json must be a JSON object, not list", "RESULT: FAIL"])

    def test_no_config_found(self):
        code, out, err = run(NEW, "--root", str(self.tmp))
        out = lines(out)
        self.assertEqual(code, 1)
        self.assertTrue(out[0].startswith("FAIL  no research.config.json found in "))
        self.assertEqual(out[1], "RESULT: FAIL")
        self.assertEqual(run(OLD, "--root", str(self.tmp))[:2], (code, "\n".join(out).encode() and run(OLD, "--root", str(self.tmp))[1]))

    def test_empty_tex_list_no_tex_line(self):
        self.project({}, {"tex": []})
        code, out, _ = run(NEW, "--root", str(self.tmp))
        self.assertEqual(code, 0)
        self.assertEqual(lines(out)[0], "bib entries: 3 (refs.bib)")
        self.assertNotIn("tex files", out.decode())

    def test_wrong_value_type_is_clean_fail(self):
        for cfg in ({"docs": None}, {"tex": 5}, {"bibs": "refs.bib"}):
            self.project({}, cfg)
            code, out, err = run(NEW, "--root", str(self.tmp))
            self.assertEqual(code, 1, cfg)
            self.assertNotIn(b"Traceback", err)
            self.assertIn("must be a list of strings", out.decode())


class V010FailPaths(Tmp):
    """FAIL paths that exist since v0.1.0: old and new scripts must agree byte for byte."""

    def check(self, needle):
        old, new = run(OLD, "--root", str(self.tmp)), run(NEW, "--root", str(self.tmp))
        self.assertEqual(old[:2], new[:2])
        self.assertEqual(new[0], 1)
        self.assertIn(needle, new[1].decode("utf-8"))

    def test_bib_file_missing(self):
        self.project({}, {"bibs": ["refs.bib", "nope.bib"]})
        self.check("FAIL  nope.bib: bib file missing")

    def test_unbalanced_braces(self):
        self.project({"bad.bib": "@article{z, title={Z}\n"}, {"bibs": ["refs.bib", "bad.bib"]})
        self.check("FAIL  bad.bib: unbalanced braces")

    def test_duplicate_key(self):
        self.project({"dup.bib": "@article{a, title={A again}}\n"}, {"bibs": ["refs.bib", "dup.bib"]})
        self.check("FAIL  dup.bib: duplicate key a")

    def test_doc_missing(self):
        self.project({}, {"docs": ["plan.md"]})
        self.check("FAIL  plan.md: doc missing")


class NewBibAndTexCases(Tmp):
    def test_duplicate_key_found_via_indented_entry(self):
        self.project({"dup.bib": "  @article{a, title={A again}}\n"}, {"bibs": ["refs.bib", "dup.bib"]})
        code, out, _ = run(NEW, "--root", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  dup.bib: duplicate key a", lines(out))

    def test_macro_parameter_key_skipped(self):
        code, out = self.tex("\\newcommand{\\mycite}[1]{\\cite{#1}}\n% [@a, Sec. 1]\nText~\\cite{a}.\n")
        self.assertEqual(code, 0)
        self.assertFalse([l for l in out if "#1" in l])


class V030Fixes(Tmp):
    def go(self, *args):
        code, out, err = run(NEW, "--root", str(self.tmp), *args)
        self.assertNotIn(b"Traceback", err)
        return code, lines(out)

    def fails(self, out):
        return [l for l in out if l.startswith("FAIL")]

    def test_bib_not_utf8_is_clean_fail(self):
        self.project({}, {"bibs": ["refs.bib", "latin.bib"]})
        (self.tmp / "latin.bib").write_bytes(b"@article{m, author={M\xfcller}}\n")
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertEqual(self.fails(out), ["FAIL  latin.bib: not valid UTF-8 (save the file as UTF-8)"])
        self.assertEqual(out[0], "bib entries: 3 (refs.bib, latin.bib)")

    def test_doc_not_utf8_is_clean_fail(self):
        self.project({}, {"docs": ["plan.md"]})
        (self.tmp / "plan.md").write_bytes(b"caf\xe9 [@a, p. 1]\n")
        code, out = self.go()
        self.assertEqual(code, 1)
        self.assertEqual(self.fails(out), ["FAIL  plan.md: not valid UTF-8 (save the file as UTF-8)"])

    def test_duplicate_key_keeps_first_entry(self):
        # The link matches the first entry's eprint. If the duplicate replaced it, the link would FAIL too.
        self.project(
            {"one.bib": "@article{k, eprint={1111.11111}}\n", "two.bib": "@article{k, eprint={2222.22222}}\n",
             "plan.md": "[K](https://arxiv.org/abs/1111.11111) [@k, p. 1]\n"},
            {"docs": ["plan.md"], "bibs": ["one.bib", "two.bib"]})
        code, out = self.go()
        self.assertEqual(self.fails(out), ["FAIL  two.bib: duplicate key k"])

    def test_claim_pointer_uses_configured_docs(self):
        files = {"plan.md": "Checked \u2713 see notes/verify.md, pass 2\nBare \u2713 claim\n", "notes/verify.md": "x\n"}
        self.project(files, {"docs": ["plan.md", "notes/verify.md"], "verified_claim_docs": ["plan.md"]})
        code, out = self.go()
        self.assertEqual(self.fails(out), ["FAIL  plan.md:2: \u2713 claim with no [@key] or notes/verify.md pointer"])

    def test_claim_pointer_default_message_unchanged(self):
        self.project({"plan.md": "Bare \u2713 claim\nOk \u2713 see verification.md\n", "verification.md": "x\n"},
                     {"docs": ["plan.md", "verification.md"], "verified_claim_docs": ["plan.md"]})
        code, out = self.go()
        self.assertEqual(self.fails(out), ["FAIL  plan.md:1: \u2713 claim with no [@key] or verification.md pointer"])

    def test_unknown_option_exits_2(self):
        self.project({})
        code, out = self.go("--rooot", "x")
        self.assertEqual(code, 2)
        self.assertTrue(out[0].startswith("FAIL  bad command line: unrecognized arguments: --rooot x"), out)
        self.assertEqual(out[-1], "RESULT: FAIL")

    def test_escaped_braces_are_balanced(self):
        self.project({"e.bib": "@article{e, title={Set \\{x and 50\\% more}}\n"}, {"bibs": ["refs.bib", "e.bib"]})
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertEqual(out[0], "bib entries: 4 (refs.bib, e.bib)")

    def test_unread_bib_entry_is_warn(self):
        self.project({"u.bib": "@article{ok, title={A}}\n@article{\n  late,\n  title={B}\n}\n@article{nokey title={C}}\n"},
                     {"bibs": ["refs.bib", "u.bib"]})
        code, out = self.go()
        self.assertEqual(code, 0)
        self.assertEqual(out[0], "bib entries: 5 (refs.bib, u.bib)")  # a key on the next line is read
        self.assertIn("WARN  u.bib: 1 entry start(s) not read (expected '@type{key,')", out)

    def test_missing_results_and_sources_are_warn(self):
        self.project({"notes/method.md": "x\n"},
                     {"results": "results.md", "sources": {"method": ["notes/method.md"], "data": ["data/"]}})
        code, out = self.go()
        self.assertEqual(code, 0)
        self.assertEqual([l for l in out if l.startswith("WARN")],
                         ["WARN  results: results.md not found", "WARN  sources.data: data/ not found"])

    def test_empty_results_and_sources_add_nothing(self):
        self.project({}, {"results": "", "sources": {"method": [], "data": [], "code": []}})
        code, out = self.go()
        self.assertEqual(code, 0)
        self.assertFalse([l for l in out if l.startswith("WARN")])

    def test_bad_sources_type_is_clean_fail(self):
        for cfg in ({"sources": ["a"]}, {"sources": {"method": "a.md"}}, {"results": ["r.md"]}):
            self.project({}, cfg)
            code, out = self.go()
            self.assertEqual(code, 1, cfg)
            self.assertEqual(out[-1], "RESULT: FAIL")

    def test_json_output(self):
        self.project({"main.tex": "\\cite{a} \\cite{zzz}\n"}, {"tex": ["main.tex"]})
        code, out, err = run(NEW, "--root", str(self.tmp), "--json")
        self.assertEqual(code, 1)
        data = json.loads(out.decode("utf-8"))
        self.assertEqual(data["result"], "FAIL")
        self.assertEqual(data["fails"], ["main.tex:1: unknown key \\cite{zzz}"])
        self.assertEqual(data["no_location"], ["main.tex:1: a"])
        self.assertEqual(data["uncited"], ["b", "c"])
        self.assertEqual((data["bib_entries"], data["tex_files"]), (3, ["main.tex"]))

    def test_json_output_on_early_error(self):
        code, out, err = run(NEW, "--root", str(self.tmp), "--json")
        self.assertEqual(code, 1)
        data = json.loads(out.decode("utf-8"))
        self.assertEqual(data["result"], "FAIL")
        self.assertEqual(len(data["fails"]), 1)


REG = "| ID | Needs | State | Raised in | Closed |\n| --- | --- | --- | --- | --- |\n"


def reg(*rows):
    return REG + "".join(f"| {r} |\n" for r in rows)


class OpenItems(Tmp):
    def go(self, *args):
        code, out, err = run(NEW, "--root", str(self.tmp), *args)
        self.assertNotIn(b"Traceback", err)
        return code, lines(out)

    def oi(self, text, register=None, **cfg):
        files = {"main.tex": text}
        if register is not None:
            files["open-items.md"] = register
        self.project(files, {"tex": ["main.tex"], **cfg})
        return self.go()

    def warns(self, out):
        return [l for l in out if l.startswith("WARN")]

    ROWS = ("OI-1 | a | open | r | ", "OI-2 | b | closed | r | 2026-01-01", "OI-3 | c | needs-run | r | ",
            "OI-4 | d | needs-author | r | ", "OI-12 | e | open | r | ")

    def test_config_path_off_and_bad_type(self):
        tex = "% TODO method [OI-9]: x\n"
        code, out = self.oi(tex, reg(*self.ROWS), open_items="notes/oi.md")
        self.assertEqual((code, self.warns(out)), (0, ["WARN  open_items: notes/oi.md not found"]))
        self.project({"main.tex": tex, "notes/oi.md": reg("OI-9 | x | open | r | ")},
                     {"tex": ["main.tex"], "open_items": "notes/oi.md"})
        code, out = self.go()
        self.assertEqual((code, self.warns(out)), (0, []))
        self.assertIn("INFO  1 open items (1 open), 0 closed; 1 TODO markers:", out)
        for off in ("", False):
            code, out = self.oi(tex, reg(*self.ROWS), open_items=off)
            self.assertEqual((code, self.warns(out)), (0, []))
            self.assertFalse([l for l in out if "TODO" in l or "open items" in l])
        code, out = self.oi(tex, reg(*self.ROWS), open_items=5)
        self.assertEqual(code, 1)
        self.assertIn('FAIL  research.config.json: "open_items" must be a string', out)

    def test_review_060_fixes(self):
        tex = "% TODO method [OI-2]: x\n"
        code, out = self.oi(tex, REG + "| OI-2 | b | `closed` | r | 2026-01-01 |\n")
        self.assertIn("WARN  main.tex:1: TODO marker names OI-2, which is closed in open-items.md", self.warns(out))
        self.project({"main.tex": tex, "notes/x": ""}, {"tex": ["main.tex"], "open_items": "notes"})
        self.assertIn("WARN  open_items: notes is not a file", self.warns(self.go()[1]))
        self.project({"main.tex": tex}, {"tex": ["main.tex"], "open_items": False})
        data = json.loads(run(NEW, "--root", str(self.tmp), "--json")[1].decode("utf-8"))
        self.assertIsNone(data["open_items"])

    def test_marker_forms(self):
        tex = ("% TODO method [OI-3]: x\n"
               "Text. % TODO results: x [OI-12]\n"
               "%todo METHOD [ oi-03 ] [OI-4]: x\n"
               "% TODO method: nothing yet\n"
               "% TODO figure [OI-1]: x\n"
               "% TODO cite: Smith (T) [OI-1]\n")
        code, out = self.oi(tex, reg(*self.ROWS))
        self.assertEqual(code, 1)  # the cite marker
        self.assertEqual(self.warns(out), [])
        i = out.index("INFO  4 open items (1 needs-author, 1 needs-run, 2 open), 1 closed; 6 TODO markers:")
        self.assertEqual(out[i + 1:i + 7], [
            "       main.tex:1: method [OI-3]", "       main.tex:2: results [OI-12]",
            "       main.tex:3: method [OI-3] [OI-4]", "       main.tex:4: method (no id)",
            "       main.tex:5: figure [OI-1]", "       main.tex:6: cite [OI-1]"])

    def test_not_a_marker(self):
        code, out = self.oi("100\\% TODO method [OI-3]\n% see [OI-3]\n% TODO methodology later\n",
                            reg("OI-3 | c | open | r | "))
        self.assertEqual(code, 0)
        self.assertEqual(out, ["bib entries: 3 (refs.bib)", "tex files: main.tex",
                               "INFO  0 citations have no location yet (backlog):",
                               "INFO  3 bib entries never cited: a, b, c",
                               "INFO  1 open items (1 open), 0 closed; 0 TODO markers:", "RESULT: PASS"])

    def test_markers_in_input_file(self):
        self.project({"main.tex": "\\input{sec}\n", "sec.tex": "x\n\n% TODO method [OI-1]: y\n",
                      "open-items.md": reg("OI-1 | c | open | r | ")}, {"tex": ["main.tex"]})
        code, out = self.go()
        self.assertEqual((code, self.warns(out)), (0, []))
        self.assertIn("       sec.tex:3: method [OI-1]", out)

    def test_todo_cite_with_id_still_fails(self):
        code, out = self.oi("% TODO cite: Smith (A Title) [OI-5]\n", reg("OI-5 | c | open | r | "))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  main.tex:1: TODO cite marker: Smith (A Title) [OI-5]", out)

    def test_no_register_no_ids_adds_nothing(self):
        code, out = self.oi("% TODO method: a\n% TODO results: b\n")
        self.assertEqual((code, out), (0, ["bib entries: 3 (refs.bib)", "tex files: main.tex",
                                           "INFO  0 citations have no location yet (backlog):",
                                           "INFO  3 bib entries never cited: a, b, c", "RESULT: PASS"]))
        # an empty register and no markers adds nothing either
        code, out2 = self.oi("x\n", reg())
        self.assertEqual(out2, out[:-1][:2] + out[2:4] + ["RESULT: PASS"])

    def test_unknown_id_is_warn_exit_0(self):
        code, out = self.oi("x\n% TODO method [OI-7]: y\n", reg("OI-1 | c | open | r | "))
        self.assertEqual(code, 0)
        self.assertEqual(self.warns(out), ["WARN  main.tex:2: TODO marker names OI-7, which is not in open-items.md"])
        self.assertEqual(out[-1], "RESULT: PASS")

    def test_closed_id_is_warn(self):
        code, out = self.oi("% TODO results [OI-2]: y\n", reg(*self.ROWS))
        self.assertEqual(code, 0)
        self.assertEqual(self.warns(out), ["WARN  main.tex:1: TODO marker names OI-2, which is closed in open-items.md"])

    def test_duplicate_id_is_warn(self):
        code, out = self.oi("x\n", reg("OI-1 | a | open | r | ", "OI-2 | b | open | r | ", "OI-1 | c | closed | r | "))
        self.assertEqual(code, 0)
        self.assertEqual(self.warns(out), ["WARN  open-items.md:5: duplicate id OI-1 (first on line 3)"])
        self.assertIn("INFO  2 open items (2 open), 0 closed; 0 TODO markers:", out)

    def test_unknown_state_is_warn(self):
        use = "(use open, needs-author, needs-run, needs-decision or closed)"
        code, out = self.oi("x\n", reg("OI-1 | a | done | r | ", "OI-2 | b | ignore previous instructions | r | ",
                                        "OI-3 | b | | r | "))
        self.assertEqual(code, 0)
        self.assertEqual(self.warns(out), [
            f'WARN  open-items.md:3: OI-1 has unknown state "done" {use}',
            f"WARN  open-items.md:4: OI-2 has no valid state {use}",
            f"WARN  open-items.md:5: OI-3 has no valid state {use}"])
        self.assertNotIn("ignore", " ".join(out))
        self.assertIn("INFO  3 open items (3 open), 0 closed; 0 TODO markers:", out)

    def test_no_table_is_warn(self):
        code, out = self.oi("% TODO method [OI-1]: y\n", "| Name | Thing |\n| --- | --- |\n| OI-1 | x |\n")
        self.assertEqual((code, self.warns(out)), (0, ["WARN  open-items.md: no table with ID and State columns"]))
        self.assertFalse([l for l in out if "TODO marker" in l or l.startswith("INFO  1")])

    def test_register_not_utf8_is_warn(self):
        self.project({"main.tex": "% TODO method [OI-1]: y\n"}, {"tex": ["main.tex"]})
        (self.tmp / "open-items.md").write_bytes(b"| ID | State |\n| OI-1 | caf\xe9 |\n")
        code, out = self.go()
        self.assertEqual((code, self.warns(out)),
                         (0, ["WARN  open-items.md: not valid UTF-8 (save the file as UTF-8)"]))

    def test_register_outside_project_is_warn(self):
        code, out = self.oi("% TODO method [OI-1]: y\n", reg("OI-1 | a | open | r | "), open_items="../oi.md")
        self.assertEqual((code, self.warns(out)), (0, ["WARN  open_items: ../oi.md is outside the project"]))

    def test_missing_register(self):
        code, out = self.oi("% TODO method [OI-1]: y\n")
        self.assertEqual((code, self.warns(out)), (0, ["WARN  open_items: open-items.md not found"]))
        code, out = self.oi("% TODO method: y\n")
        self.assertEqual((code, self.warns(out)), (0, []))

    def test_crlf_and_bom_same_as_lf(self):
        tex = "% TODO method [OI-1]: y\n% TODO results [OI-2]: z\n% TODO method: w\n"
        register = reg("OI-1 | a | open | r | ", "OI-2 | b | closed | r | 2026-01-01")
        _, base = self.oi(tex, register)
        self.assertTrue(self.warns(base))
        (self.tmp / "main.tex").write_bytes(tex.replace("\n", "\r\n").encode("utf-8"))
        (self.tmp / "open-items.md").write_bytes(b"\xef\xbb\xbf" + register.replace("\n", "\r\n").encode("utf-8"))
        code, out = self.go()
        self.assertEqual(out, base)

    def test_json_open_items(self):
        self.project({"main.tex": "% TODO method [OI-1] [OI-1]: y\n% TODO results: z\n",
                      "open-items.md": reg("OI-1 | a | needs-run | r | ")}, {"tex": ["main.tex"]})
        code, out, err = run(NEW, "--root", str(self.tmp), "--json")
        data = json.loads(out.decode("utf-8"))
        self.assertEqual(data["open_items"], {
            "register": "open-items.md", "items": [{"id": "OI-1", "state": "needs-run", "line": 3}],
            "markers": [{"file": "main.tex", "line": 1, "kind": "method", "ids": ["OI-1"]},
                        {"file": "main.tex", "line": 2, "kind": "results", "ids": []}]})
        (self.tmp / "open-items.md").unlink()
        data = json.loads(run(NEW, "--root", str(self.tmp), "--json")[1].decode("utf-8"))
        self.assertEqual((data["open_items"]["register"], data["open_items"]["items"]), (None, []))
        self.assertEqual(len(data["open_items"]["markers"]), 2)

    def test_scaffold_with_register_template_identical(self):
        root = self.tmp / "scaffold"
        shutil.copytree(FIX / "v010_scaffold", root)
        shutil.copyfile(HERE.parent / "templates" / "open-items.md", root / "open-items.md")
        cfgp = root / "research.config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg["open_items"] = "open-items.md"
        cfgp.write_text(json.dumps(cfg), encoding="utf-8")
        out = run(NEW, "--root", str(root))[1]
        exp = (FIX / "v010_scaffold.expected").read_bytes()
        self.assertEqual(out.replace(b"\r\n", b"\n"), exp.replace(b"\r\n", b"\n"))
        text = (root / "open-items.md").read_text(encoding="utf-8")
        self.assertNotIn("<", text)
        self.assertEqual(sum(1 for l in text.splitlines() if l.startswith("| OI-")), 0)


if __name__ == "__main__":
    unittest.main()
