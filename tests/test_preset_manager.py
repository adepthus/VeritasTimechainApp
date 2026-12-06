import os
import sys
import json
import shutil
import tempfile
import unittest

# Dodanie ścieżki projektu do sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shader_presets import ShaderPresetManager, PRESETS

class TestShaderPresetManager(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="tcshader_test_")
        self.original_dir = ShaderPresetManager.USER_PRESETS_DIR
        ShaderPresetManager.USER_PRESETS_DIR = self.test_dir

    def tearDown(self):
        ShaderPresetManager.USER_PRESETS_DIR = self.original_dir
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_load_all_presets_includes_builtins(self):
        all_presets = ShaderPresetManager.load_all_presets()
        self.assertGreater(len(all_presets), 0)
        self.assertIn("1. Cyber Hologram", all_presets)
        self.assertTrue(all_presets["1. Cyber Hologram"]["metadata"]["is_builtin"])

    def test_save_and_load_user_preset(self):
        sample_glsl = "void main() { gl_FragColor = vec4(1.0, 0.0, 0.0, 1.0); }"
        filepath, preset_data = ShaderPresetManager.save_user_preset(
            name="Zorza Polarna Test",
            author="Tester",
            category="Audio Reactive",
            description="Testowy shader z efektem zorzy",
            tags="audio, plasma, neon",
            glsl_code=sample_glsl,
            knob_values={"speed": 1.5, "glow": 2.0},
            rack_bypasses={"warp": True, "optics": False},
            surface_geo={"show_texture": True, "font_bold": True},
            palette={"active": True, "color_a": "#ff0000"},
            mod_matrix=[["audio_bass", "glow", 0.8]]
        )

        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(filepath.endswith(".tcshader"))

        all_presets = ShaderPresetManager.load_all_presets()
        display_name = "⭐ Zorza Polarna Test"
        self.assertIn(display_name, all_presets)

        loaded = all_presets[display_name]
        self.assertEqual(loaded["metadata"]["name"], "Zorza Polarna Test")
        self.assertEqual(loaded["metadata"]["author"], "Tester")
        self.assertEqual(loaded["shader"]["glsl_code"], sample_glsl)
        self.assertEqual(loaded["parameters"]["knob_values"]["speed"], 1.5)
        self.assertEqual(loaded["modulation_matrix"], [["audio_bass", "glow", 0.8]])

    def test_export_and_import_preset_file(self):
        sample_glsl = "void main() { gl_FragColor = vec4(0.0, 1.0, 0.0, 1.0); }"
        export_file = os.path.join(self.test_dir, "exported_shader.tcshader")

        preset_data = {
            "format_version": "1.0",
            "metadata": {
                "name": "Eksportowany Kwant",
                "author": "Satoshi",
                "category": "Bitcoin Telemetry",
                "tags": ["quantum", "btc"]
            },
            "shader": {
                "glsl_code": sample_glsl
            },
            "parameters": {
                "knob_values": {"warp": 5.0}
            }
        }

        exported_path = ShaderPresetManager.export_preset_to_file(preset_data, export_file)
        self.assertTrue(os.path.exists(exported_path))

        target_filepath, imported = ShaderPresetManager.import_preset_from_file(exported_path)
        self.assertTrue(os.path.exists(target_filepath))
        self.assertEqual(imported["metadata"]["name"], "Eksportowany Kwant")
        self.assertEqual(imported["shader"]["glsl_code"], sample_glsl)

    def test_export_and_import_bundle(self):
        sample_presets = [
            {
                "metadata": {"name": "Shader 1", "author": "User1"},
                "shader": {"glsl_code": "// code 1"}
            },
            {
                "metadata": {"name": "Shader 2", "author": "User2"},
                "shader": {"glsl_code": "// code 2"}
            }
        ]

        bundle_path = os.path.join(self.test_dir, "test_bundle.tcshaderpack")
        ShaderPresetManager.export_bundle(bundle_path, sample_presets)
        self.assertTrue(os.path.exists(bundle_path))

        count = ShaderPresetManager.import_bundle(bundle_path)
        self.assertEqual(count, 2)

        all_presets = ShaderPresetManager.load_all_presets()
        self.assertIn("⭐ Shader 1", all_presets)
        self.assertIn("⭐ Shader 2", all_presets)

    def test_delete_user_preset(self):
        filepath, _ = ShaderPresetManager.save_user_preset(
            name="Do Usunięcia",
            author="Tester",
            category="Test",
            description="",
            tags=[],
            glsl_code="// code",
            knob_values={},
            rack_bypasses={},
            surface_geo={},
            palette={},
            mod_matrix=[]
        )
        self.assertTrue(os.path.exists(filepath))
        res = ShaderPresetManager.delete_user_preset(filepath)
        self.assertTrue(res)
        self.assertFalse(os.path.exists(filepath))

    def test_presets_count_is_70_with_pack2(self):
        """Weryfikuje przebudowany Master Bank: dokładnie 70 presetów (32 klasyki + 38 nowe z Ultra RT Pack II)."""
        from shader_presets import MASTER_BANK_COUNT, CLASSIC_PRESET_NAMES, NEW_PRESET_NAMES
        self.assertEqual(len(PRESETS), MASTER_BANK_COUNT)
        self.assertEqual(len(PRESETS), 70,
            f"Oczekiwano 70 kuratorowanych presetów, otrzymano {len(PRESETS)}")
        self.assertEqual(len(CLASSIC_PRESET_NAMES), 32)
        self.assertEqual(len(NEW_PRESET_NAMES), 38)
        self.assertEqual(set(CLASSIC_PRESET_NAMES) & set(NEW_PRESET_NAMES), set())
        self.assertEqual(set(CLASSIC_PRESET_NAMES) | set(NEW_PRESET_NAMES), set(PRESETS.keys()))

    def test_preset_numbering_contiguous_1_to_70(self):
        """Weryfikuje ciągłość numeracji 1-70 (żaden numer nie brakuje, żaden się nie powtarza)."""
        import re
        numbers = []
        for name in PRESETS.keys():
            m = re.match(r'^(\d+)\.', name)
            self.assertIsNotNone(m, f"Preset '{name}' nie ma numeru na początku nazwy")
            numbers.append(int(m.group(1)))
        self.assertEqual(sorted(numbers), list(range(1, 71)),
            f"Numeracja presetów nie jest ciągła 1-70. "
            f"Brakujące: {set(range(1, 71)) - set(numbers)}, "
            f"Nadmiarowe: {set(numbers) - set(range(1, 71))}")

    def test_all_nine_categories_present(self):
        """Weryfikuje, że infer_category() rozpoznaje 9 kategorii I-IX (I-VIII po 8 + IX: 6)."""
        cats = ShaderPresetManager.get_presets_by_category()
        self.assertEqual(len(cats), 9,
            f"Oczekiwano 9 kategorii, jest {len(cats)}: {list(cats.keys())}")
        for cat_name, presets in cats.items():
            expected = 6 if cat_name.startswith("IX.") else 8
            self.assertEqual(len(presets), expected,
                f"Kategoria '{cat_name}' powinna mieć {expected} presetów, ma {len(presets)}!")

    def test_every_preset_has_valid_glsl_and_schema_fields(self):
        """Weryfikuje poprawność zawartości GLSL oraz pól metadanych Schema 2.0 dla każdego z 70 presetów."""
        all_presets = ShaderPresetManager.load_all_presets()
        self.assertEqual(len(all_presets), 70)

        for name, preset in all_presets.items():
            # 1. Weryfikacja metadanych
            meta = preset.get("metadata", {})
            self.assertEqual(meta.get("name"), name, f"Niezgodność nazwy w metadanych dla '{name}'")
            self.assertTrue(meta.get("is_builtin"), f"Preset '{name}' powinien mieć is_builtin=True")
            self.assertIn("category", meta)
            self.assertTrue(len(meta["category"]) > 0)

            # 2. Weryfikacja kodu GLSL
            shader = preset.get("shader", {})
            glsl = shader.get("glsl_code", "")
            self.assertIsInstance(glsl, str)
            self.assertGreater(len(glsl), 30, f"Kod GLSL dla '{name}' jest podejrzanie krótki!")
            self.assertTrue("void main" in glsl or "mainImage" in glsl or "gl_FragColor" in glsl,
                            f"Kod GLSL dla '{name}' nie zawiera funkcji main ani wyjścia koloru!")


if __name__ == "__main__":
    unittest.main()
