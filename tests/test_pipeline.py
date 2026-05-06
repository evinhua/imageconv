"""Tests for pipeline module and CLI integration."""

from PIL import Image
from click.testing import CliRunner

from imgconv.pipeline import run_pipeline
from imgconv.transform import Resize, Rotate
from imgconv.edit import Brightness
from imgconv.cli import cli


class TestRunPipeline:
    def test_empty_pipeline(self):
        img = Image.new("RGB", (10, 10))
        result = run_pipeline(img, [])
        assert result is img

    def test_single_op(self):
        img = Image.new("RGB", (100, 80))
        result = run_pipeline(img, [Resize(width=50, height=40)])
        assert result.size == (50, 40)

    def test_chained_ops(self):
        img = Image.new("RGB", (100, 80))
        ops = [Resize(width=50, height=40), Rotate(90), Brightness(1.2)]
        result = run_pipeline(img, ops)
        assert result.size == (40, 50)  # rotated

    def test_order_matters(self):
        img = Image.new("RGB", (100, 80))
        # Resize then rotate
        r1 = run_pipeline(img.copy(), [Resize(width=50, height=40), Rotate(90)])
        # Rotate then resize
        r2 = run_pipeline(img.copy(), [Rotate(90), Resize(width=50, height=40)])
        assert r1.size != r2.size


class TestCLI:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_convert_basic(self, tiny_png, output_dir):
        runner = CliRunner()
        out = str(output_dir / "out.jpg")
        result = runner.invoke(cli, ["convert", str(tiny_png), "-f", "jpeg", "-o", out])
        assert result.exit_code == 0
        assert (output_dir / "out.jpg").exists()

    def test_convert_to_dir(self, tiny_png, output_dir):
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tiny_png), "-f", "webp", "-o", str(output_dir)])
        assert result.exit_code == 0

    def test_convert_no_format_error(self, tiny_png):
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tiny_png)])
        assert result.exit_code == 2

    def test_convert_dry_run(self, tiny_png, output_dir):
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tiny_png), "-f", "jpeg", "--dry-run"])
        assert result.exit_code == 0
        assert "[dry-run]" in result.output

    def test_convert_no_overwrite(self, tiny_png, output_dir):
        """When output file exists and --force not given, original content preserved."""
        out = output_dir / "test.jpg"
        out.write_text("existing")
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tiny_png), "-f", "jpeg", "-o", str(out)])
        # Should fail because file exists
        assert result.exit_code != 0 or out.read_text() == "existing"

    def test_convert_force_overwrite(self, tiny_png, output_dir):
        out = output_dir / "test.jpg"
        out.write_text("existing")
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tiny_png), "-f", "jpeg", "-o", str(output_dir), "--force"])
        assert result.exit_code == 0

    def test_inspect(self, tiny_png):
        runner = CliRunner()
        result = runner.invoke(cli, ["inspect", str(tiny_png)])
        assert result.exit_code == 0
        assert "10×10" in result.output

    def test_inspect_json(self, tiny_png):
        runner = CliRunner()
        result = runner.invoke(cli, ["inspect", str(tiny_png), "--json"])
        assert result.exit_code == 0
        assert '"width": 10' in result.output

    def test_no_matching_files(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["convert", str(tmp_path / "nonexistent*.png"), "-f", "jpeg"])
        assert result.exit_code == 2
