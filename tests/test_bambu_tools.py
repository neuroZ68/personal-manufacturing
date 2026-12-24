"""Tests for bambu_presets.py, bambu_project.py and bambu_slice.py.

Standard library only. The real slicer is never started: preset trees and 3MF archives are built
here, and the slicing flow runs against a small stand-in program written by the test.

  python3 -m unittest discover -s tests -v
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "skills", "personal-manufacturing", "scripts")
sys.path.insert(0, SCRIPTS)

import bambu_presets  # noqa: E402
import bambu_project  # noqa: E402
import bambu_slice  # noqa: E402

PRINTER = "Test Printer 0.4 nozzle"
PROCESS = "0.20mm Standard @Test"
FILAMENT = "Test PLA @Test 0.4 nozzle"


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


def run_cli(module, argv):
    """Run a tool's main() and return (exit status, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = module.main(argv)
        except SystemExit as exc:          # argparse leaves this way on a usage error
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def make_live_tree(root, vendor="BBL"):
    """A small system preset folder: three-level chains, an include, a name with a slash."""
    base = os.path.join(root, vendor)
    machine, process, filament = (os.path.join(base, k) for k in ("machine", "process", "filament"))
    write_json(os.path.join(machine, "fdm_machine_common.json"), {
        "type": "machine", "name": "fdm_machine_common", "from": "system", "instantiation": "false",
        "machine_start_gcode": "BASE START", "machine_end_gcode": "BASE END",
        "printable_area": ["0x0", "200x0", "200x200", "0x200"],
        "nozzle_diameter": ["0.4"], "retraction_length": ["0.8"]})
    write_json(os.path.join(machine, "fdm_two_nozzle_common.json"), {
        "type": "machine", "name": "fdm_two_nozzle_common", "inherits": "fdm_machine_common",
        "from": "system", "instantiation": "false", "nozzle_diameter": ["0.4", "0.4"],
        "retraction_length": ["0.8", "0.8", "0.8", "2", "2", "2"], "machine_end_gcode": "MID END"})
    write_json(os.path.join(machine, PRINTER + " template machine_start_gcode.json"), {
        "name": PRINTER + " template machine_start_gcode", "instantiation": "false",
        "machine_start_gcode": "TEMPLATE START", "machine_end_gcode": "TEMPLATE END"})
    write_json(os.path.join(machine, PRINTER + ".json"), {
        "type": "machine", "name": PRINTER, "inherits": "fdm_two_nozzle_common", "from": "system",
        "setting_id": "GM999", "instantiation": "true",
        "include": [PRINTER + " template machine_start_gcode"],
        "printer_model": "Test Printer", "machine_end_gcode": "OWN END"})
    write_json(os.path.join(machine, "Test Printer.json"), {
        "type": "machine_model", "name": "Test Printer", "nozzle_diameter": "0.4"})

    write_json(os.path.join(process, "fdm_process_common.json"), {
        "type": "process", "name": "fdm_process_common", "from": "system", "instantiation": "false",
        "layer_height": "0.2", "wall_loops": "2", "sparse_infill_density": "15%",
        "enable_prime_tower": "1", "outer_wall_speed": ["200"], "compatible_printers": []})
    write_json(os.path.join(process, "fdm_process_dual.json"), {
        "type": "process", "name": "fdm_process_dual", "inherits": "fdm_process_common",
        "from": "system", "instantiation": "false",
        "outer_wall_speed": ["200", "500", "500", "50", "50", "50"]})
    write_json(os.path.join(process, PROCESS + ".json"), {
        "type": "process", "name": PROCESS, "inherits": "fdm_process_dual", "from": "system",
        "setting_id": "GP999", "instantiation": "true", "compatible_printers": [PRINTER]})

    write_json(os.path.join(filament, "fdm_filament_common.json"), {
        "type": "filament", "name": "fdm_filament_common", "from": "system",
        "instantiation": "false", "filament_type": ["PLA"], "nozzle_temperature": ["220"],
        "filament_max_volumetric_speed": ["12"]})
    write_json(os.path.join(filament, "Test PLA @base.json"), {
        "type": "filament", "name": "Test PLA @base", "inherits": "fdm_filament_common",
        "from": "system", "instantiation": "false", "filament_max_volumetric_speed": ["18"]})
    write_json(os.path.join(filament, "fdm_filament_template_dual.json"), {
        "type": "filament", "name": "fdm_filament_template_dual", "from": "system",
        "instantiation": "false", "filament_retraction_length": ["nil"] * 6})
    write_json(os.path.join(filament, FILAMENT + ".json"), {
        "type": "filament", "name": FILAMENT, "inherits": "Test PLA @base", "from": "system",
        "setting_id": "GF999", "instantiation": "true", "include": ["fdm_filament_template_dual"],
        "nozzle_temperature": ["220"] * 6, "filament_max_volumetric_speed": ["18"] * 6,
        "compatible_printers": [PRINTER]})
    # a name with a slash is stored under another file name
    write_json(os.path.join(filament, "Support PLA-PETG @Test.json"), {
        "type": "filament", "name": "Support PLA/PETG @Test", "inherits": "fdm_filament_common",
        "from": "system", "instantiation": "true"})
    # data files that are not presets sit in the same folder
    write_json(os.path.join(filament, "filament_name_map.json"), {"some": "table"})
    return root


MODEL = """<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">
 <metadata name="Application">BambuStudio-02.09.02.65</metadata>
 <resources>
  <object id="2" type="model">
   <components>
    <component p:path="/3D/Objects/object_1.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
  <object id="4" type="model">
   <components>
    <component p:path="/3D/Objects/object_2.model" objectid="3" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
  <object id="6" type="model">
   <mesh>
    <vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices>
    <triangles><triangle v1="0" v2="1" v3="2"/></triangles>
   </mesh>
  </object>
 </resources>
 <build>
  <item objectid="2" transform="1 0 0 0 1 0 0 0 1 100 110 5" printable="1"/>
  <item objectid="4" transform="0 -1 0 1 0 0 0 0 1 150.5 60 2.5" printable="1"/>
  <item objectid="6" transform="1 0 0 0 1 0 0 0 1 20 30 0" printable="0"/>
 </build>
</model>
"""

MODEL_SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <!-- a comment that a rewrite should keep -->
  <object id="2">
    <metadata key="name" value="body"/>
    <metadata face_count="12"/>
    <part id="1" subtype="normal_part">
      <metadata key="name" value="body &amp; base"/>
      <metadata key="matrix" value="1 0 0 7 0 1 0 8 0 0 1 9 0 0 0 1"/>
      <metadata key="extruder" value="2"/>
      <metadata key="wall_loops" value="4"/>
      <mesh_stat face_count="12" edges_fixed="0"/>
    </part>
  </object>
  <object id="4">
    <metadata key="name" value="lid"/>
    <metadata key="extruder" value="1"/>
    <metadata key="brim_type" value="outer_only"/>
    <part id="3" subtype="normal_part">
      <metadata key="name" value="lid part"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <metadata key="extruder" value="2"/>
    </part>
  </object>
  <object id="6">
    <metadata key="name" value="plain"/>
    <part id="5" subtype="normal_part">
      <metadata key="name" value="plain part"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="first"/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <metadata key="filament_maps" value="2 2"/>
    <metadata key="gcode_file" value="Metadata/plate_1.gcode"/>
    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>
    <model_instance>
      <metadata key="object_id" value="2"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="101"/>
    </model_instance>
  </plate>
  <plate>
    <metadata key="plater_id" value="12"/>
    <metadata key="plater_name" value="second"/>
    <metadata key="locked" value="false"/>
    <metadata key="gcode_file" value="Metadata/plate_12.gcode"/>
    <model_instance>
      <metadata key="object_id" value="4"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="102"/>
    </model_instance>
    <model_instance>
      <metadata key="object_id" value="6"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="103"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="2" instance_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" offset="0 0 0" />
  </assemble>
</config>
"""

SLICE_INFO = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <header>
    <header_item key="X-BBL-Client-Type" value="slicer"/>
    <header_item key="X-BBL-Client-Version" value="02.09.02.65"/>
  </header>
  <plate>
    <metadata key="index" value="1"/>
    <metadata key="prediction" value="3725"/>
    <metadata key="weight" value="12.50"/>
    <metadata key="filament_maps" value="2 2"/>
    <filament id="1" type="PLA" color="#FFFFFF" used_m="2.00" used_g="6.00"/>
    <filament id="2" type="PLA" color="#000000" used_m="2.10" used_g="6.50"/>
    <layer_filament_lists>
      <layer_filament_list filament_list="0" layer_ranges="0 48" />
      <layer_filament_list filament_list="1" layer_ranges="49 99" />
    </layer_filament_lists>
  </plate>
  <plate>
    <metadata key="index" value="12"/>
    <metadata key="prediction" value="59"/>
    <metadata key="weight" value="1.00"/>
    <metadata key="filament_maps" value="1 1"/>
    <filament id="1" type="PLA" color="#FFFFFF" used_m="0.30" used_g="1.00"/>
  </plate>
</config>
"""

GCODE = ("; HEADER_BLOCK_START\n; BambuStudio 02.09.02.65\n"
         "; model printing time: 58m 0s; total estimated time: 1h 2m 5s\n"
         "; total layer number: 100\n; max_z_height: 20.00\n; HEADER_BLOCK_END\nG28\n")

PNG = bytes(bytearray(range(256))) * 9          # stands in for a picture: must survive untouched
MESH = b"<model><!-- a mesh file that no edit may touch -->" + bytes(bytearray(range(32, 127))) * 40 + b"</model>"


def project_settings(filaments=2):
    return {
        "name": "project_settings", "from": "project", "version": "02.09.02.65",
        "printer_settings_id": PRINTER, "printer_model": "Test Printer",
        "print_settings_id": PROCESS, "curr_bed_type": "Textured PEI Plate",
        "nozzle_diameter": ["0.4", "0.4"],
        "filament_settings_id": [FILAMENT] * filaments,
        "filament_colour": ["#FFFFFF", "#000000", "#FF0000"][:filaments],
        "filament_type": ["PLA"] * filaments,
        "inherits_group": [PROCESS] + [FILAMENT] * filaments + [PRINTER],
        "different_settings_to_system": ["wall_loops"] + [""] * filaments + [""],
        "filament_map_mode": "Auto For Flush", "filament_map": ["2"] * filaments,
        "flush_volumes_matrix": [str(i) for i in range(filaments * filaments)],
        "flush_multiplier": "1",
    }


def make_project(path, sliced=True, settings=None, extra=None):
    """A small project archive with two plates (numbers 1 and 12)."""
    members = [
        ("[Content_Types].xml", b"<Types/>", zipfile.ZIP_DEFLATED),
        ("3D/3dmodel.model", MODEL.encode(), zipfile.ZIP_DEFLATED),
        ("3D/Objects/object_1.model", MESH, zipfile.ZIP_DEFLATED),
        ("3D/Objects/object_2.model", MESH[::-1], zipfile.ZIP_DEFLATED),
        ("Metadata/plate_1.png", PNG, zipfile.ZIP_STORED),
        ("Metadata/plate_12.png", PNG[::-1], zipfile.ZIP_STORED),
        ("Metadata/project_settings.config",
         json.dumps(settings or project_settings(), indent=4).encode(), zipfile.ZIP_DEFLATED),
        ("Metadata/model_settings.config", MODEL_SETTINGS.encode(), zipfile.ZIP_DEFLATED),
    ]
    if sliced:
        members += [
            ("Metadata/plate_1.gcode", GCODE.encode(), zipfile.ZIP_DEFLATED),
            ("Metadata/plate_1.gcode.md5", b"0" * 32, zipfile.ZIP_DEFLATED),
            ("Metadata/plate_1.json", b"{}", zipfile.ZIP_DEFLATED),
            ("Metadata/plate_12.gcode", GCODE.encode(), zipfile.ZIP_DEFLATED),
            ("Metadata/plate_12.gcode.md5", b"1" * 32, zipfile.ZIP_DEFLATED),
            ("Metadata/plate_12.json", b"{}", zipfile.ZIP_DEFLATED),
            ("Metadata/slice_info.config", SLICE_INFO.encode(), zipfile.ZIP_DEFLATED),
            ("Metadata/filament_sequence.json", b"{}", zipfile.ZIP_DEFLATED),
        ]
    members += list(extra or [])
    with zipfile.ZipFile(path, "w") as z:
        for name, data, method in members:
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 1, 10, 0, 0)), data, method)
    return path


def members_of(path):
    with zipfile.ZipFile(path) as z:
        return dict((n, z.read(n)) for n in z.namelist())


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def plate_meta(path):
    """{plate number: {key: value}} from model_settings.config."""
    root = bambu_project.parse_xml(members_of(path)["Metadata/model_settings.config"])
    out = {}
    for plate in root.findall("plate"):
        values = dict((m.get("key"), m.get("value")) for m in plate.findall("metadata"))
        out[int(values["plater_id"])] = values
    return out


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bambu_tools_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.live = make_live_tree(os.path.join(self.tmp, "live"))
        self.store = bambu_presets.PresetStore([("live", self.live)])

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def profile(self, kind, name, filename, sets=None, colour=None, new_name=None):
        profile, _, _ = bambu_presets.flatten(self.store, kind, name, sets or [], new_name, colour)
        path = self.path(filename)
        write_json(path, profile)
        return path


# ------------------------------------------------------------------------------------------
# bambu_presets.py
# ------------------------------------------------------------------------------------------

class FlattenTests(TempDirCase):
    def test_three_level_chain_with_include(self):
        merged, chain = self.store.resolve("machine", PRINTER)
        self.assertEqual([e.stem for e in chain],
                         ["fdm_machine_common", "fdm_two_nozzle_common",
                          PRINTER + " template machine_start_gcode", PRINTER])
        self.assertEqual(merged["printable_area"][1], "200x0")              # from the base
        self.assertEqual(merged["nozzle_diameter"], ["0.4", "0.4"])          # middle over base
        self.assertEqual(merged["machine_start_gcode"], "TEMPLATE START")    # include over parents
        self.assertEqual(merged["machine_end_gcode"], "OWN END")             # own keys over include
        self.assertNotIn("inherits", merged)
        self.assertNotIn("include", merged)

    def test_flatten_keeps_the_stock_name_in_inherits(self):
        profile, _, _ = bambu_presets.flatten(self.store, "process", PROCESS, [("wall_loops", "4")],
                                              new_name="0.20mm Mine @Test")
        self.assertEqual(profile["inherits"], PROCESS)
        self.assertEqual(profile["name"], "0.20mm Mine @Test")
        self.assertEqual(profile["from"], "User")
        self.assertEqual(profile["type"], "process")
        self.assertNotIn("setting_id", profile)
        self.assertEqual(profile["wall_loops"], "4")
        self.assertEqual(profile["layer_height"], "0.2")

    def test_set_is_repeated_to_the_stock_list_length(self):
        profile, _, _ = bambu_presets.flatten(
            self.store, "filament", FILAMENT, [("filament_max_volumetric_speed", "5")])
        self.assertEqual(profile["filament_max_volumetric_speed"], ["5"] * 6)
        profile, _, _ = bambu_presets.flatten(self.store, "process", PROCESS, [("wall_loops", "4")])
        self.assertEqual(profile["wall_loops"], "4")                         # a single value stays single

    def test_set_refuses_a_list_of_the_wrong_length(self):
        with self.assertRaises(bambu_presets.PresetError) as caught:
            bambu_presets.flatten(self.store, "filament", FILAMENT,
                                  [bambu_presets.parse_assignment('nozzle_temperature=["210","215"]')])
        self.assertIn("6 values", str(caught.exception))
        profile, _, _ = bambu_presets.flatten(
            self.store, "filament", FILAMENT,
            [bambu_presets.parse_assignment('nozzle_temperature=["210","215"]')], allow_reshape=True)
        self.assertEqual(profile["nozzle_temperature"], ["210", "215"])

    def test_set_of_a_key_outside_the_chain_is_written_with_a_note(self):
        profile, _, notes = bambu_presets.flatten(self.store, "process", PROCESS,
                                                  [("brim_type", "outer_only")])
        self.assertEqual(profile["brim_type"], "outer_only")
        self.assertEqual(len(notes), 1)
        self.assertIn("brim_type", notes[0])

    def test_colour_only_for_filaments(self):
        profile, _, _ = bambu_presets.flatten(self.store, "filament", FILAMENT, colour="#90ff1a")
        self.assertEqual(profile["filament_colour"], ["#90FF1A"])
        with self.assertRaises(bambu_presets.PresetError):
            bambu_presets.flatten(self.store, "process", PROCESS, colour="#90FF1A")
        with self.assertRaises(bambu_presets.PresetError):
            bambu_presets.flatten(self.store, "filament", FILAMENT, colour="green")

    def test_printer_model_file_is_not_a_preset(self):
        with self.assertRaises(bambu_presets.PresetError) as caught:
            bambu_presets.flatten(self.store, "machine", "Test Printer")
        self.assertIn("printer model", str(caught.exception))

    def test_name_with_a_slash_is_found_by_its_name_key(self):
        merged, chain = self.store.resolve("filament", "Support PLA/PETG @Test")
        self.assertEqual(chain[-1].stem, "Support PLA-PETG @Test")
        self.assertEqual(merged["filament_type"], ["PLA"])

    def test_missing_preset_names_close_matches(self):
        with self.assertRaises(bambu_presets.PresetError) as caught:
            self.store.resolve("process", "0.20mm Standard @Tset")
        self.assertIn(PROCESS, str(caught.exception))

    def test_flatten_command_writes_a_file(self):
        out = self.path("p.json")
        code, stdout, _ = run_cli(bambu_presets, [
            "flatten", "process", PROCESS, "-o", out, "--presets", self.live,
            "--set", "wall_loops=4", "--set", "outer_wall_speed=120"])
        self.assertEqual(code, 0)
        with open(out) as fh:
            written = json.load(fh)
        self.assertEqual(written["outer_wall_speed"], ["120"] * 6)
        self.assertIn("outer_wall_speed, wall_loops", stdout)

    def test_list_command(self):
        code, stdout, _ = run_cli(bambu_presets, ["list", "machine", "--presets", self.live])
        self.assertEqual(code, 0)
        self.assertIn("machine\t%s\t[presets, BBL]" % PRINTER, stdout)
        self.assertNotIn("fdm_machine_common", stdout)       # base presets need --all
        self.assertNotIn("machine\tTest Printer\t", stdout)  # the printer model file is not a preset
        code, stdout, _ = run_cli(bambu_presets, ["list", "--presets", self.live, "--match", "pla/petg"])
        self.assertIn("Support PLA/PETG @Test", stdout)
        self.assertIn("# 1 presets", stdout)


class SearchOrderTests(TempDirCase):
    def setUp(self):
        super(SearchOrderTests, self).setUp()
        self.bundled = os.path.join(self.tmp, "bundled")
        bbl = os.path.join(self.bundled, "BBL", "process")
        write_json(os.path.join(bbl, "fdm_process_common.json"), {
            "type": "process", "name": "fdm_process_common", "instantiation": "false",
            "layer_height": "0.2", "wall_loops": "9", "old_key": "bundled"})
        write_json(os.path.join(bbl, "fdm_process_dual.json"), {
            "type": "process", "name": "fdm_process_dual", "inherits": "fdm_process_common",
            "instantiation": "false", "outer_wall_speed": ["1"] * 6})
        write_json(os.path.join(bbl, PROCESS + ".json"), {
            "type": "process", "name": PROCESS, "inherits": "fdm_process_dual",
            "instantiation": "true", "wall_loops": "9"})
        write_json(os.path.join(bbl, "Only Bundled @Test.json"), {
            "type": "process", "name": "Only Bundled @Test", "inherits": "fdm_process_common",
            "instantiation": "true", "only_here": "1"})
        other = os.path.join(self.bundled, "Other", "process")
        write_json(os.path.join(other, "fdm_process_common.json"), {
            "type": "process", "name": "fdm_process_common", "instantiation": "false",
            "layer_height": "0.3", "wall_loops": "7"})
        write_json(os.path.join(other, "Other Process.json"), {
            "type": "process", "name": "Other Process", "inherits": "fdm_process_common",
            "instantiation": "true"})
        for vendor in ("BBL", "Other"):
            write_json(os.path.join(self.bundled, vendor, "process", "Shared Name.json"), {
                "type": "process", "name": "Shared Name", "inherits": "fdm_process_common",
                "instantiation": "true", "vendor_mark": vendor})
        self.both = bambu_presets.PresetStore([("live", self.live), ("bundled", self.bundled)])

    def test_presets_are_found_by_the_printer_they_serve(self):
        """A preset named after one printer often lists others; its own list or its parent's decides."""
        folder = os.path.join(self.live, "BBL", "process")
        write_json(os.path.join(folder, "Fast @BigOne.json"), {
            "type": "process", "name": "Fast @BigOne", "inherits": "fdm_process_common", "instantiation": "true",
            "compatible_printers": ["Maker BigOne 0.4 nozzle", "Maker Small1 0.4 nozzle"]})
        write_json(os.path.join(folder, "Faster @BigOne.json"), {
            "type": "process", "name": "Faster @BigOne", "inherits": "Fast @BigOne", "instantiation": "true"})
        store = bambu_presets.PresetStore([("live", self.live)])
        names = lambda **more: [n for n, _, _ in store.listing("process", **more)]
        self.assertEqual(names(printer="small1 0.4"), ["Fast @BigOne", "Faster @BigOne"])
        self.assertEqual(names(printer="Small1 0.6"), [])
        self.assertEqual(names(printer="Small"), [])                    # whole words: a Small10 is another printer
        self.assertEqual(names(match="Small1"), [])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            bambu_presets.main(["list", "process", "--match", "Small1", "--presets", self.live])
        self.assertIn('try --for "Small1"', out.getvalue())

    def test_live_folder_wins_over_bundled(self):
        merged, chain = self.both.resolve("process", PROCESS)
        self.assertEqual(merged["wall_loops"], "2")
        self.assertNotIn("old_key", merged)
        self.assertTrue(all(e.label == "live" for e in chain))

    def test_bundled_is_used_when_live_lacks_the_preset(self):
        merged, chain = self.both.resolve("process", "Only Bundled @Test")
        self.assertEqual(merged["only_here"], "1")
        self.assertEqual([e.label for e in chain], ["live", "bundled"])    # its parent is the live one
        self.assertEqual(merged["wall_loops"], "2")

    def test_ambiguous_name_is_reported(self):
        with self.assertRaises(bambu_presets.PresetError) as caught:
            self.both.resolve("process", "Shared Name")
        message = str(caught.exception)
        self.assertIn("ambiguous", message)
        self.assertIn("BBL", message)
        self.assertIn("Other", message)
        merged, _ = self.both.resolve("process", "Shared Name", vendor="Other")
        self.assertEqual(merged["vendor_mark"], "Other")
        self.assertEqual(merged["wall_loops"], "7")

    def test_parent_is_taken_from_the_childs_vendor(self):
        merged, chain = self.both.resolve("process", "Other Process")
        self.assertEqual(merged["layer_height"], "0.3")
        self.assertEqual([e.vendor for e in chain], ["Other", "Other"])

    def test_two_files_with_one_name_in_one_folder_are_ambiguous(self):
        write_json(os.path.join(self.live, "BBL", "process", "copy", PROCESS + ".json"),
                   {"type": "process", "name": PROCESS, "instantiation": "true"})
        store = bambu_presets.PresetStore([("live", self.live)])
        with self.assertRaises(bambu_presets.PresetError) as caught:
            store.resolve("process", PROCESS)
        self.assertIn("ambiguous", str(caught.exception))

    def test_cycle_is_reported_not_looped(self):
        folder = os.path.join(self.live, "BBL", "process")
        write_json(os.path.join(folder, "Loop A.json"), {"name": "Loop A", "inherits": "Loop B"})
        write_json(os.path.join(folder, "Loop B.json"), {"name": "Loop B", "inherits": "Loop C"})
        write_json(os.path.join(folder, "Loop C.json"), {"name": "Loop C", "include": ["Loop A"]})
        store = bambu_presets.PresetStore([("live", self.live)])
        with self.assertRaises(bambu_presets.PresetError) as caught:
            store.resolve("process", "Loop A")
        self.assertIn("loops", str(caught.exception))
        self.assertIn("Loop A > Loop B > Loop C > Loop A", str(caught.exception))

    def test_presets_environment_variable(self):
        old = os.environ.get(bambu_presets.PRESETS_ENV)
        os.environ[bambu_presets.PRESETS_ENV] = os.pathsep.join([self.live, self.bundled])
        try:
            roots = bambu_presets.preset_roots()
        finally:
            if old is None:
                del os.environ[bambu_presets.PRESETS_ENV]
            else:
                os.environ[bambu_presets.PRESETS_ENV] = old
        self.assertEqual([path for _, path in roots], [self.live, self.bundled])
        self.assertEqual(bambu_presets.preset_roots([self.bundled])[0][1], self.bundled)
        with self.assertRaises(bambu_presets.PresetError):
            bambu_presets.preset_roots([os.path.join(self.tmp, "nowhere")])

    def test_a_vendor_folder_can_be_given_directly(self):
        store = bambu_presets.PresetStore([("presets", os.path.join(self.live, "BBL"))])
        merged, chain = store.resolve("process", PROCESS)
        self.assertEqual(merged["wall_loops"], "2")
        self.assertEqual(chain[-1].vendor, "BBL")


class ChangesTests(TempDirCase):
    def test_finds_an_override_and_ignores_bookkeeping(self):
        profile, _, _ = bambu_presets.flatten(
            self.store, "filament", FILAMENT, [("filament_max_volumetric_speed", "5")],
            new_name="My PLA", colour="#123456")
        report = bambu_presets.own_changes(self.store, profile)
        self.assertEqual(report.kind, "filament")
        self.assertEqual(report.changed, ["filament_max_volumetric_speed"])
        self.assertEqual(report.detail["filament_max_volumetric_speed"], (["18"] * 6, ["5"] * 6))
        self.assertEqual(report.unknown, [])
        self.assertEqual(report.reshaped, [])

    def test_unchanged_profile_has_no_changes(self):
        for kind, name in (("machine", PRINTER), ("process", PROCESS), ("filament", FILAMENT)):
            profile, _, _ = bambu_presets.flatten(self.store, kind, name)
            self.assertEqual(bambu_presets.own_changes(self.store, profile).changed, [])

    def test_single_value_equal_to_a_one_item_list_is_no_change(self):
        profile, _, _ = bambu_presets.flatten(self.store, "filament", "Test PLA @base")
        profile["filament_type"] = "PLA"
        self.assertEqual(bambu_presets.own_changes(self.store, profile).changed, [])

    def test_program_default_listed_only_when_it_differs(self):
        same, _, _ = bambu_presets.flatten(self.store, "process", PROCESS, [("brim_type", "auto_brim")])
        self.assertEqual(bambu_presets.own_changes(self.store, same).changed, [])
        other, _, _ = bambu_presets.flatten(
            self.store, "process", PROCESS,
            [("brim_type", "outer_only"), ("support_remove_small_overhang", "0"), ("wall_loops", "3")])
        self.assertEqual(bambu_presets.own_changes(self.store, other).changed,
                         ["brim_type", "support_remove_small_overhang", "wall_loops"])

    def test_key_in_neither_place_is_reported_not_listed(self):
        profile, _, _ = bambu_presets.flatten(self.store, "process", PROCESS, [("made_up_key", "1")])
        report = bambu_presets.own_changes(self.store, profile)
        self.assertEqual(report.changed, [])
        self.assertEqual(report.unknown, ["made_up_key"])
        self.assertTrue(any("made_up_key" in w for w in bambu_presets.warnings_for(report, "process")))
        report = bambu_presets.own_changes(self.store, profile, extra_defaults={"made_up_key": "0"})
        self.assertEqual(report.changed, ["made_up_key"])

    def test_a_different_number_of_values_is_flagged(self):
        profile, _, _ = bambu_presets.flatten(self.store, "filament", FILAMENT)
        profile["nozzle_temperature"] = ["230"]
        report = bambu_presets.own_changes(self.store, profile)
        self.assertEqual(report.changed, ["nozzle_temperature"])
        self.assertEqual(report.reshaped, ["nozzle_temperature"])
        self.assertTrue(bambu_presets.warnings_for(report, "filament 1"))

    def test_profile_without_inherits_is_refused(self):
        with self.assertRaises(bambu_presets.PresetError):
            bambu_presets.own_changes(self.store, {"type": "process", "wall_loops": "3"})

    def test_changes_command_json(self):
        path = self.profile("process", PROCESS, "p.json", [("wall_loops", "4")])
        code, stdout, _ = run_cli(bambu_presets, ["changes", path, "--json", "--presets", self.live])
        self.assertEqual(code, 0)
        data = json.loads(stdout)
        self.assertEqual(data["changed"], ["wall_loops"])
        self.assertEqual(data["stock_preset"], PROCESS)
        self.assertEqual(data["detail"]["wall_loops"], {"stock": "2", "profile": "4"})


class MarkTests(TempDirCase):
    def setUp(self):
        super(MarkTests, self).setUp()
        self.process = self.profile("process", PROCESS, "process.json",
                                    [("wall_loops", "4"), ("enable_prime_tower", "0"),
                                     ("brim_type", "outer_only")])
        self.white = self.profile("filament", FILAMENT, "white.json", colour="#FFFFFF")
        self.black = self.profile("filament", FILAMENT, "black.json",
                                  [("filament_max_volumetric_speed", "5")], colour="#000000")
        self.project = make_project(self.path("in.gcode.3mf"))

    def test_slots_in_order_and_other_members_untouched(self):
        out = self.path("out.gcode.3mf")
        before = digest(self.project)
        code, stdout, stderr = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.white, self.black, "-o", out,
            "--presets", self.live])
        self.assertEqual(code, 0, stderr)
        self.assertEqual(digest(self.project), before)                    # the input is not touched
        old, new = members_of(self.project), members_of(out)
        self.assertEqual(json.loads(new["Metadata/project_settings.config"])["different_settings_to_system"],
                         ["brim_type;enable_prime_tower;wall_loops", "", "filament_max_volumetric_speed", ""])
        self.assertEqual(list(old), list(new))                            # same members, same order
        for name in old:
            if name != "Metadata/project_settings.config":
                self.assertEqual(old[name], new[name], name)
        settings_old = json.loads(old["Metadata/project_settings.config"])
        settings_new = json.loads(new["Metadata/project_settings.config"])
        settings_old.pop("different_settings_to_system")
        settings_new.pop("different_settings_to_system")
        self.assertEqual(settings_old, settings_new)                      # nothing else in the settings moved
        with zipfile.ZipFile(self.project) as a, zipfile.ZipFile(out) as b:
            self.assertEqual([i.compress_type for i in a.infolist()], [i.compress_type for i in b.infolist()])
            self.assertEqual([i.date_time for i in a.infolist()], [i.date_time for i in b.infolist()])

    def test_filament_order_matters(self):
        out = self.path("out.gcode.3mf")
        code, _, stderr = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.black, self.white, "-o", out,
            "--presets", self.live])
        self.assertEqual(code, 0)
        slots = json.loads(members_of(out)["Metadata/project_settings.config"])["different_settings_to_system"]
        self.assertEqual(slots[1:3], ["filament_max_volumetric_speed", ""])
        self.assertIn("check the order", stderr)                          # the colours do not line up

    def test_wrong_number_of_filaments_is_refused(self):
        code, _, stderr = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.white, "-o", self.path("out.3mf"),
            "--presets", self.live])
        self.assertEqual(code, 1)
        self.assertIn("2 filament slots", stderr)
        self.assertFalse(os.path.exists(self.path("out.3mf")))

    def test_needs_an_output_or_in_place(self):
        before = digest(self.project)
        code, _, stderr = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.white, self.black, "--presets", self.live])
        self.assertEqual(code, 1)
        self.assertIn("--in-place", stderr)
        self.assertEqual(digest(self.project), before)
        code, _, _ = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.white, self.black, "--in-place",
            "--presets", self.live])
        self.assertEqual(code, 0)
        self.assertNotEqual(digest(self.project), before)

    def test_machine_profile_fills_the_printer_slot(self):
        machine = self.profile("machine", PRINTER, "machine.json", [("retraction_length", "1.2")])
        out = self.path("out.gcode.3mf")
        code, _, _ = run_cli(bambu_presets, [
            "mark", self.project, self.process, self.white, self.black, "-o", out,
            "--machine", machine, "--presets", self.live])
        self.assertEqual(code, 0)
        slots = json.loads(members_of(out)["Metadata/project_settings.config"])["different_settings_to_system"]
        self.assertEqual(slots[-1], "retraction_length")
        self.assertEqual(len(slots), 4)


# ------------------------------------------------------------------------------------------
# bambu_project.py
# ------------------------------------------------------------------------------------------

class ProjectEditTests(TempDirCase):
    def setUp(self):
        super(ProjectEditTests, self).setUp()
        self.project = make_project(self.path("in.gcode.3mf"))
        self.out = self.path("out.3mf")

    def assert_others_identical(self, changed):
        old, new = members_of(self.project), members_of(self.out)
        for name in new:
            if name not in changed:
                self.assertEqual(old[name], new[name], name)

    def test_strip_slice_removes_every_plates_cache(self):
        before = digest(self.project)
        code, stdout, _ = run_cli(bambu_project, ["strip-slice", self.project, "-o", self.out])
        self.assertEqual(code, 0)
        self.assertEqual(digest(self.project), before)
        names = set(members_of(self.out))
        for gone in ("Metadata/plate_1.gcode", "Metadata/plate_1.gcode.md5", "Metadata/plate_1.json",
                     "Metadata/plate_12.gcode", "Metadata/plate_12.gcode.md5", "Metadata/plate_12.json",
                     "Metadata/slice_info.config", "Metadata/filament_sequence.json"):
            self.assertNotIn(gone, names)
        for kept in ("Metadata/plate_1.png", "Metadata/plate_12.png", "3D/Objects/object_1.model",
                     "Metadata/project_settings.config"):
            self.assertIn(kept, names)
        plates = plate_meta(self.out)
        self.assertEqual(plates[1]["gcode_file"], "")
        self.assertEqual(plates[12]["gcode_file"], "")
        self.assertEqual(plates[1]["thumbnail_file"], "Metadata/plate_1.png")
        self.assert_others_identical(["Metadata/model_settings.config"])
        self.assertFalse(bambu_project.info(self.out)["cached_slice"])
        # the rewritten XML keeps its comment and its escaped characters
        text = members_of(self.out)["Metadata/model_settings.config"].decode()
        self.assertIn("a comment that a rewrite should keep", text)
        self.assertIn("body &amp; base", text)

    def test_strip_slice_of_an_unsliced_project_changes_nothing(self):
        blank = make_project(self.path("blank.3mf"), sliced=False)
        text = MODEL_SETTINGS.replace('value="Metadata/plate_1.gcode"', 'value=""').replace(
            'value="Metadata/plate_12.gcode"', 'value=""')
        bambu_project.rewrite_archive(blank, blank, {"Metadata/model_settings.config": text.encode()})
        report = bambu_project.strip_slice(blank, self.out)
        self.assertEqual(report["dropped"], [])
        self.assertEqual(members_of(blank), members_of(self.out))

    def test_pin_nozzles_sets_both_places(self):
        code, _, stderr = run_cli(bambu_project, ["pin-nozzles", self.project, "--map", "1", "2", "-o", self.out])
        self.assertEqual(code, 0, stderr)
        plates = plate_meta(self.out)
        for number in (1, 12):                      # plate 12 had no map entries: they are added
            self.assertEqual(plates[number]["filament_map_mode"], "Manual")
            self.assertEqual(plates[number]["filament_maps"], "1 2")
        cfg = json.loads(members_of(self.out)["Metadata/project_settings.config"])
        self.assertEqual(cfg["filament_map_mode"], "Manual")
        self.assertEqual(cfg["filament_map"], ["1", "2"])
        self.assert_others_identical(["Metadata/model_settings.config", "Metadata/project_settings.config"])
        data = bambu_project.info(self.out)
        self.assertEqual(data["nozzle_map"]["project_settings"], {"mode": "Manual", "map": ["1", "2"]})
        self.assertEqual(data["nozzle_map"]["plates"]["12"], {"mode": "Manual", "map": ["1", "2"]})

    def test_pin_nozzles_one_plate_only(self):
        code, _, _ = run_cli(bambu_project, ["pin-nozzles", self.project, "--map", "1", "1",
                                             "--plate", "12", "-o", self.out])
        self.assertEqual(code, 0)
        plates = plate_meta(self.out)
        self.assertEqual(plates[12]["filament_maps"], "1 1")
        self.assertEqual(plates[1]["filament_map_mode"], "Auto For Flush")
        code, _, stderr = run_cli(bambu_project, ["pin-nozzles", self.project, "--map", "1", "1",
                                                  "--plate", "3", "-o", self.out])
        self.assertEqual(code, 1)
        self.assertIn("no plate 3", stderr)

    def test_purge_matrix_is_repeated_once_only(self):
        bambu_project.pin_nozzles(self.project, self.out, ["1", "1"])
        cfg = json.loads(members_of(self.out)["Metadata/project_settings.config"])
        self.assertEqual(cfg["flush_volumes_matrix"], ["0", "1", "2", "3", "0", "1", "2", "3"])
        self.assertEqual(cfg["flush_multiplier"], ["1", "1"])       # a bare "1" must not become "11"
        again = self.path("again.3mf")
        report = bambu_project.pin_nozzles(self.out, again, ["1", "1"])
        cfg = json.loads(members_of(again)["Metadata/project_settings.config"])
        self.assertEqual(len(cfg["flush_volumes_matrix"]), 8)
        self.assertEqual(cfg["flush_multiplier"], ["1", "1"])
        self.assertFalse(any("repeated" in note for note in report["notes"]))

    def test_one_filament_matrix(self):
        single = make_project(self.path("single.3mf"), settings=project_settings(1))
        bambu_project.pin_nozzles(single, self.out, ["1"])
        cfg = json.loads(members_of(self.out)["Metadata/project_settings.config"])
        self.assertEqual(cfg["flush_volumes_matrix"], ["0", "0"])
        bambu_project.pin_nozzles(self.out, self.out, ["1"])
        cfg = json.loads(members_of(self.out)["Metadata/project_settings.config"])
        self.assertEqual(cfg["flush_volumes_matrix"], ["0", "0"])

    def test_pin_nozzles_checks_the_map(self):
        for bad in (["1"], ["1", "1", "1"], ["1", "3"], ["1", "main"], ["0", "1"]):
            code, _, stderr = run_cli(bambu_project, ["pin-nozzles", self.project, "--map"] + bad + ["-o", self.out])
            self.assertEqual(code, 1, bad)
            self.assertTrue(stderr.startswith("error:"))
        self.assertFalse(os.path.exists(self.out))

    def test_object_filaments_copies_up_only_where_missing(self):
        code, stdout, _ = run_cli(bambu_project, ["object-filaments", self.project, "-o", self.out])
        self.assertEqual(code, 0)
        objects = dict((o["id"], o) for o in bambu_project.info(self.out)["objects"])
        self.assertEqual(objects["2"]["filament"], 2)        # copied up from its part
        self.assertEqual(objects["4"]["filament"], 1)        # had its own: left alone
        self.assertEqual(objects["4"]["parts"][0]["filament"], 2)
        self.assertIsNone(objects["6"]["filament"])          # no part names one: nothing to copy
        self.assertIn("object 2: filament 2", stdout)
        self.assert_others_identical(["Metadata/model_settings.config"])
        # the new entry sits right after the object's name
        root = bambu_project.parse_xml(members_of(self.out)["Metadata/model_settings.config"])
        keys = [m.get("key") for m in root.find("object").findall("metadata")]
        self.assertEqual(keys[:2], ["name", "extruder"])
        # a second run has nothing left to do and copies every member unchanged
        again = self.path("again.3mf")
        report = bambu_project.object_filaments(self.out, again)
        self.assertEqual(report["objects_given_a_filament"], [])
        self.assertEqual(members_of(self.out), members_of(again))

    def test_colour_change_writes_the_marker(self):
        code, stdout, stderr = run_cli(bambu_project, [
            "colour-change", self.project, "--z", "9.6", "--filament", "2",
            "--z", "4.6", "--filament", "1", "--plate", "12", "-o", self.out])
        self.assertEqual(code, 0, stderr)
        text = members_of(self.out)["Metadata/custom_gcode_per_layer.xml"].decode()
        self.assertEqual(text.splitlines(), [
            '<?xml version="1.0" encoding="utf-8"?>',
            "<custom_gcodes_per_layer>",
            "<plate>",
            '<plate_info id="12"/>',
            '<layer top_z="4.6" type="2" extruder="1" color="#FFFFFF" extra="" gcode="tool_change"/>',
            '<layer top_z="9.6" type="2" extruder="2" color="#000000" extra="" gcode="tool_change"/>',
            '<mode value="MultiAsSingle"/>',
            "</plate>",
            "</custom_gcodes_per_layer>"])
        self.assert_others_identical(["Metadata/custom_gcode_per_layer.xml"])
        self.assertEqual(list(members_of(self.out))[-1], "Metadata/custom_gcode_per_layer.xml")

    def test_colour_change_adds_to_and_replaces_existing_marks(self):
        first = self.path("first.3mf")
        bambu_project.colour_change(self.project, first, [(4.6, 2, None)])
        bambu_project.colour_change(first, self.out, [(9.6, 1, "#00FF00"), (4.6, 1, None)])
        layers = bambu_project.info(self.out)["custom_gcode_per_layer"]["1"]["layers"]
        self.assertEqual([(l["top_z"], l["extruder"], l["color"]) for l in layers],
                         [("4.6", "1", "#FFFFFF"), ("9.6", "1", "#00FF00")])
        replaced = self.path("replaced.3mf")
        bambu_project.colour_change(self.out, replaced, [(2.0, 2, None)], replace=True)
        layers = bambu_project.info(replaced)["custom_gcode_per_layer"]["1"]["layers"]
        self.assertEqual([l["top_z"] for l in layers], ["2.0"])

    def test_colour_change_needs_a_slot_for_the_filament(self):
        code, _, stderr = run_cli(bambu_project, ["colour-change", self.project, "--z", "5",
                                                  "--filament", "3", "-o", self.out])
        self.assertEqual(code, 1)
        self.assertIn("2 filament slots", stderr)
        self.assertFalse(os.path.exists(self.out))
        code, _, stderr = run_cli(bambu_project, ["colour-change", self.project, "--z", "5",
                                                  "--filament", "3", "--allow-missing-filament",
                                                  "-o", self.out])
        self.assertEqual(code, 0)
        self.assertIn('extruder="3"', members_of(self.out)["Metadata/custom_gcode_per_layer.xml"].decode())

    def test_colour_change_argument_errors(self):
        for argv in (["--z", "5"], ["--z", "5", "--z", "6", "--filament", "2"],
                     ["--z", "-1", "--filament", "2"], ["--z", "5", "--filament", "0"],
                     ["--z", "5", "--filament", "2", "--colour", "red"]):
            code, _, _ = run_cli(bambu_project, ["colour-change", self.project] + argv + ["-o", self.out])
            self.assertEqual(code, 1, argv)

    def test_the_output_may_not_be_the_input(self):
        before = digest(self.project)
        code, _, stderr = run_cli(bambu_project, ["strip-slice", self.project, "-o", self.project])
        self.assertEqual(code, 1)
        self.assertIn("in place", stderr)
        self.assertEqual(digest(self.project), before)

    def test_not_a_project(self):
        junk = self.path("junk.3mf")
        with open(junk, "w") as fh:
            fh.write("not a zip")
        code, _, stderr = run_cli(bambu_project, ["info", junk])
        self.assertEqual(code, 1)
        self.assertIn("cannot open", stderr)

    def test_combined_edit_in_one_pass(self):
        report = bambu_project.edit_project(self.project, self.out, strip=True, nozzle_map=["1", "1"],
                                            object_filaments=True,
                                            changed_settings=["a;b", "", "c", ""])
        self.assertEqual(report["nozzle_map"], ["1", "1"])
        data = bambu_project.info(self.out)
        self.assertFalse(data["cached_slice"])
        self.assertEqual(data["changed_settings"]["slots"],
                         {"process": ["a", "b"], "filaments": [[], ["c"]], "printer": []})
        self.assertEqual(data["nozzle_map"]["plates"]["1"], {"mode": "Manual", "map": ["1", "1"]})
        with self.assertRaises(bambu_project.ProjectError):
            bambu_project.set_changed_settings(self.project, self.out, ["a", "b"])


class InfoTests(TempDirCase):
    def test_info_json_on_a_synthetic_project(self):
        project = make_project(self.path("in.gcode.3mf"))
        code, stdout, _ = run_cli(bambu_project, ["info", project, "--json"])
        self.assertEqual(code, 0)
        data = json.loads(stdout)
        self.assertEqual(data["application"], "BambuStudio-02.09.02.65")
        self.assertEqual(data["printer"]["preset"], PRINTER)
        self.assertEqual(data["printer"]["bed_type"], "Textured PEI Plate")
        self.assertEqual(data["process"], {"preset": PROCESS, "stock_preset": PROCESS})
        self.assertEqual([f["colour"] for f in data["filaments"]], ["#FFFFFF", "#000000"])
        self.assertEqual(data["changed_settings"]["slots"],
                         {"process": ["wall_loops"], "filaments": [[], []], "printer": []})
        self.assertTrue(data["cached_slice"])

        plates = dict((p["index"], p) for p in data["plates"])
        self.assertEqual(sorted(plates), [1, 12])
        self.assertEqual(plates[1]["name"], "first")
        self.assertEqual(plates[1]["slice"]["prediction_s"], 3725.0)
        self.assertEqual(plates[1]["slice"]["time"], "1h 2m 5s")
        self.assertEqual(plates[1]["slice"]["weight_g"], 12.5)
        self.assertEqual(plates[1]["slice"]["layers"], 100)
        self.assertEqual(plates[1]["slice"]["filaments"][1]["used_g"], 6.5)
        self.assertEqual(plates[1]["slice"]["layer_filaments"][1], {"filaments": [2], "layers": [49, 99]})
        self.assertEqual(plates[12]["slice"]["time"], "0m 59s")
        self.assertEqual(len(plates[12]["instances"]), 2)

        self.assertEqual(data["nozzle_map"]["project_settings"], {"mode": "Auto For Flush", "map": ["2", "2"]})
        self.assertEqual(data["nozzle_map"]["plates"]["1"], {"mode": "Auto For Flush", "map": ["2", "2"]})
        self.assertEqual(data["nozzle_map"]["plates"]["12"], {"mode": None, "map": None})
        self.assertEqual(data["nozzle_map"]["slice_information"], {"1": ["2", "2"], "12": ["1", "1"]})

        objects = dict((o["id"], o) for o in data["objects"])
        self.assertIsNone(objects["2"]["filament"])
        self.assertEqual(objects["2"]["mesh_files"], ["/3D/Objects/object_1.model"])
        part = objects["2"]["parts"][0]
        self.assertEqual((part["name"], part["filament"], part["settings"], part["offset"], part["faces"]),
                         ("body & base", 2, {"wall_loops": "4"}, [7.0, 8.0, 9.0], 12))
        self.assertEqual(objects["4"]["filament"], 1)
        self.assertEqual(objects["4"]["settings"], {"brim_type": "outer_only"})
        self.assertTrue(objects["6"]["inline_mesh"])

        items = data["build_items"]
        self.assertEqual(items[0]["position"], [100.0, 110.0, 5.0])
        self.assertFalse(items[0]["turned_or_scaled"])
        self.assertEqual(items[0]["plate"], 1)
        self.assertTrue(items[1]["turned_or_scaled"])
        self.assertEqual(items[1]["plate"], 12)
        self.assertFalse(items[2]["printable"])

    def test_info_text_and_an_unsliced_project(self):
        project = make_project(self.path("plain.3mf"), sliced=False)
        code, stdout, _ = run_cli(bambu_project, ["info", project])
        self.assertEqual(code, 0)
        self.assertIn("cached slice: no", stdout)
        self.assertIn('plate 12 "second"', stdout)
        self.assertIn("not sliced", stdout)
        self.assertIn("object 2 instance 0: 100.000 110.000 5.000", stdout)
        self.assertIn("filament (not set at object level)", stdout)


# ------------------------------------------------------------------------------------------
# bambu_slice.py
# ------------------------------------------------------------------------------------------

FAKE_SLICER = r'''#!%(python)s
"""Stand-in for the slicer in tests. It copies the behaviour the flow depends on:
it groups every filament onto nozzle 2 unless a project without a cached slice pins a Manual
map, it writes the filament on the part only, and it leaves result.json in its working folder."""
import json, os, re, sys, zipfile
args = sys.argv[1:]
def opt(name):
    return args[args.index(name) + 1] if name in args else None
record = os.environ.get("FAKE_SLICER_RECORD")
if record:
    with open(record, "a") as fh:
        fh.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
def finish(code, text):
    with open("result.json", "w") as fh:
        json.dump({"return_code": code, "error_string": text}, fh)
    sys.exit(0 if code == 0 else 156)
if "--slice" not in args:
    sys.exit(99)
if os.environ.get("FAKE_SLICER_FAIL"):
    print("pretend log line")
    finish(-100, "pretend failure")
project = args[-1] if args[-1].endswith(".3mf") and args[-2] != "--export-3mf" else None
members = {}
if project:
    with zipfile.ZipFile(project) as z:
        members = dict((n, z.read(n)) for n in z.namelist())
if "Metadata/project_settings.config" in members:
    cfg = json.loads(members["Metadata/project_settings.config"])
    settings = members["Metadata/model_settings.config"].decode()
    count = len(cfg["filament_settings_id"])
    mode = re.search(r'key="filament_map_mode" value="([^"]*)"', settings)
    maps = re.search(r'key="filament_maps" value="([^"]*)"', settings)
    cached = "Metadata/plate_1.gcode" in members
    if mode and mode.group(1) == "Manual" and maps and not cached:
        used = maps.group(1)
    else:
        used = " ".join(["2"] * count)
else:
    machine_path, process_path = opt("--load-settings").split(";")
    machine, process = json.load(open(machine_path)), json.load(open(process_path))
    filaments = [json.load(open(p)) for p in opt("--load-filaments").split(";")]
    listed = {"plate_name": "", "objects": [{"filaments": [1]}]}         # a model file: one object, no project
    if opt("--load-assemble-list"):
        listed = json.load(open(opt("--load-assemble-list")))["plates"][0]
    count = len(filaments)
    used = " ".join(["2"] * count)
    cfg = {"printer_settings_id": machine["name"], "print_settings_id": process["name"],
           "nozzle_diameter": machine["nozzle_diameter"], "curr_bed_type": opt("--curr-bed-type"),
           "filament_settings_id": [f["name"] for f in filaments],
           "filament_colour": [f["filament_colour"][0] for f in filaments],
           "filament_type": ["PLA"] * count, "different_settings_to_system": [""] * (count + 2),
           "filament_map_mode": "Auto For Flush", "filament_map": ["2"] * count,
           "flush_volumes_matrix": ["0"] * (count * count * 2), "flush_multiplier": ["1", "1"]}
    objects = "".join(
        '  <object id="%%d">\n    <metadata key="name" value="assemble_%%d"/>\n'
        '    <part id="%%d" subtype="normal_part">\n      <metadata key="name" value="part"/>\n'
        '      <metadata key="extruder" value="%%d"/>\n    </part>\n  </object>\n'
        %% (2 * i + 2, i + 1, 2 * i + 1, o["filaments"][0]) for i, o in enumerate(listed["objects"]))
    settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + objects +
                '  <plate>\n    <metadata key="plater_id" value="1"/>\n'
                '    <metadata key="plater_name" value="%%s"/>\n'
                '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
                '    <metadata key="filament_maps" value="%%s"/>\n'
                '    <metadata key="gcode_file" value=""/>\n  </plate>\n</config>\n'
                %% (listed["plate_name"], used))
    members = {"3D/3dmodel.model": b'<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources/><build/></model>'}
settings = re.sub(r'(key="gcode_file" value=")[^"]*"', r'\1Metadata/plate_1.gcode"', settings)
cfg["curr_bed_type"] = opt("--curr-bed-type")
seconds = 100 if set(used.split()) == set(["1"]) else 200
info = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <plate>\n'
        '    <metadata key="index" value="1"/>\n    <metadata key="prediction" value="%%d"/>\n'
        '    <metadata key="weight" value="3.50"/>\n    <metadata key="filament_maps" value="%%s"/>\n'
        %% (seconds, used))
for i in range(count):
    info += '    <filament id="%%d" type="PLA" color="%%s" used_m="1.00" used_g="%%s"/>\n' %% (
        i + 1, cfg["filament_colour"][i], "3.50" if i == 0 else "0.00")
info += "  </plate>\n</config>\n"
members.update({
    "Metadata/project_settings.config": json.dumps(cfg, indent=4).encode(),
    "Metadata/model_settings.config": settings.encode(),
    "Metadata/slice_info.config": info.encode(),
    "Metadata/plate_1.gcode": b"; HEADER_BLOCK_START\n; total layer number: 100\n; HEADER_BLOCK_END\n",
    "Metadata/plate_1.gcode.md5": b"0" * 32,
})
with zipfile.ZipFile(os.path.join(opt("--outputdir"), opt("--export-3mf")), "w") as z:
    for name, data in members.items():
        z.writestr(name, data)
finish(0, "Success.")
'''


class SliceCommandTests(unittest.TestCase):
    APP = os.path.join(os.sep, "fake", "BambuStudio")

    def test_command_for_an_assemble_list(self):
        cmd = bambu_slice.build_command(
            self.APP, "Textured PEI Plate", "/work/first", "first.gcode.3mf",
            machine="/p/m.json", process="/p/p.json", filaments=["/p/a.json", "/p/b.json"],
            assemble_list="/work/assemble_list.json")
        self.assertEqual(cmd, [
            self.APP, "--debug", "2", "--curr-bed-type", "Textured PEI Plate", "--slice", "0",
            "--orient", "0", "--load-settings", "/p/m.json;/p/p.json",
            "--load-filaments", "/p/a.json;/p/b.json",
            "--load-assemble-list", "/work/assemble_list.json",
            "--outputdir", "/work/first", "--export-3mf", "first.gcode.3mf"])

    def test_command_for_a_project(self):
        cmd = bambu_slice.build_command(self.APP, "Textured PEI Plate", "/work/second",
                                        "second.gcode.3mf", plate=2, project="/work/in.3mf")
        self.assertEqual(cmd, [
            self.APP, "--debug", "2", "--curr-bed-type", "Textured PEI Plate", "--slice", "2",
            "--orient", "0", "--arrange", "0", "--outputdir", "/work/second",
            "--export-3mf", "second.gcode.3mf", "/work/in.3mf"])
        self.assertNotIn("--load-settings", cmd)

    def test_command_always_slices_and_checks_its_inputs(self):
        cmd = bambu_slice.build_command(self.APP, "X", "/w", "o.3mf", project="/w/in.3mf")
        self.assertIn("--slice", cmd)                 # without it the binary would open its window
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.build_command(self.APP, "X", "/w", "o.3mf")
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.build_command(self.APP, "X", "/w", "o.3mf", project="/a.3mf", assemble_list="/l.json")
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.build_command(self.APP, "X", "/w", "o.3mf", machine="/a;b/m.json",
                                      process="/p.json", project="/a.3mf")

    def test_stl_spec(self):
        self.assertEqual(bambu_slice.parse_stl_spec("part.stl"), ("part.stl", 1, None))
        self.assertEqual(bambu_slice.parse_stl_spec("dir/part.stl:2"), ("dir/part.stl", 2, None))
        self.assertEqual(bambu_slice.parse_stl_spec("part.stl:2:5"), ("part.stl", 2, 5))
        self.assertEqual(bambu_slice.parse_stl_spec("C:\\parts\\lid.stl:3"), ("C:\\parts\\lid.stl", 3, None))
        self.assertEqual(bambu_slice.parse_stl_spec("C:\\parts\\lid.stl"), ("C:\\parts\\lid.stl", 1, None))
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.parse_stl_spec("part.stl:0")


def ascii_cube(path, x=90.0, y=90.0, z=0.0, size=20.0):
    corners = [(x + dx * size, y + dy * size, z + dz * size)
               for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    lines = ["solid cube"]
    for a, b, c, d in faces:
        for tri in ((a, b, c), (a, c, d)):
            lines += [" facet normal 0 0 0", "  outer loop"]
            lines += ["   vertex %g %g %g" % corners[i] for i in tri]
            lines += ["  endloop", " endfacet"]
    lines.append("endsolid cube")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


class SliceInputTests(TempDirCase):
    def test_stl_bounds_ascii_and_binary(self):
        cube = ascii_cube(self.path("cube.stl"))
        self.assertEqual(bambu_slice.stl_bounds(cube), ((90.0, 90.0, 0.0), (110.0, 110.0, 20.0)))
        binary = self.path("tri.stl")
        with open(binary, "wb") as fh:
            fh.write(b"\0" * 80 + struct.pack("<I", 2))
            fh.write(struct.pack("<12fH", 0, 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0))
            fh.write(struct.pack("<12fH", 0, 0, 1, -1, 0, 0.5, 2, 2, 2, 3, 3, 3, 0))
        self.assertEqual(bambu_slice.stl_bounds(binary), ((-1.0, 0.0, 0.5), (7.0, 8.0, 9.0)))
        self.assertIsNone(bambu_slice.stl_bounds(self.path("missing.stl")))

    def test_placement_warnings(self):
        machine = {"printable_area": ["0x0", "200x0", "200x200", "0x200"]}
        self.assertEqual(bambu_slice.placement_warnings(ascii_cube(self.path("ok.stl")), machine), [])
        off = bambu_slice.placement_warnings(ascii_cube(self.path("off.stl"), x=-10.0), machine)
        self.assertEqual(len(off), 1)
        self.assertIn("outside the 200 x 200 mm bed", off[0])
        high = bambu_slice.placement_warnings(ascii_cube(self.path("high.stl"), z=5.0), machine)
        self.assertIn("starts at z 5.00", high[0])

    def test_stl_objects_and_the_assemble_list(self):
        a, b, c = (ascii_cube(self.path(n)) for n in ("a.stl", "b.stl", "c.stl"))
        objects = bambu_slice.stl_objects([a, b + ":2:7", c + ":1:7"], 2)
        self.assertEqual([o["assemble_index"] for o in objects], [[1], [2], [2]])
        self.assertEqual([o["filaments"] for o in objects], [[1], [2], [1]])
        self.assertTrue(all(o["count"] == 1 and o["pos_x"] == [0.0] and o["pos_z"] == [0.0] for o in objects))
        self.assertTrue(all(os.path.isabs(o["path"]) for o in objects))
        dest = bambu_slice.write_assemble_list(objects, "plate name", self.path("list.json"))
        with open(dest) as fh:
            data = json.load(fh)
        self.assertEqual(list(data), ["plates"])
        self.assertEqual(data["plates"][0]["plate_name"], "plate name")
        self.assertIs(data["plates"][0]["need_arrange"], False)
        self.assertEqual(len(data["plates"][0]["objects"]), 3)
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.stl_objects([a + ":3"], 2)                 # only two filament profiles
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.stl_objects([self.path("nope.stl")], 1)

    def test_parts_list_paths_are_made_absolute(self):
        os.makedirs(self.path("parts"))
        ascii_cube(self.path("parts", "a.stl"))
        source = self.path("parts", "list.json")
        write_json(source, {"plates": [{"plate_name": "p", "need_arrange": False, "objects": [
            {"path": "a.stl", "count": 1, "filaments": [1], "assemble_index": [1],
             "pos_x": [0.0], "pos_y": [0.0], "pos_z": [0.0]}]}]})
        dest, paths = bambu_slice.normalise_parts_list(source, self.path("out.json"), 1)
        self.assertEqual(paths, [self.path("parts", "a.stl")])
        with open(dest) as fh:
            self.assertEqual(json.load(fh)["plates"][0]["objects"][0]["path"], self.path("parts", "a.stl"))
        with self.assertRaises(bambu_slice.SliceError):
            bambu_slice.normalise_parts_list(source, self.path("out.json"), 0)

    def test_unflattened_profile_is_refused(self):
        stock = bambu_presets.load_profile(os.path.join(self.live, "BBL", "machine", PRINTER + ".json"))
        with self.assertRaises(bambu_slice.SliceError) as caught:
            bambu_slice.check_profile(stock, "machine", "m.json")
        self.assertIn("flatten", str(caught.exception))
        flat, _, _ = bambu_presets.flatten(self.store, "machine", PRINTER)
        bambu_slice.check_profile(flat, "machine", "m.json")
        self.assertEqual(bambu_slice.nozzle_count(flat), 2)


def make_model_file(path, settings=True):
    """A 3MF as Claude 3D Builds writes it (December 2026): shapes, and settings for single parts, but no project."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("3D/3dmodel.model", MODEL)
        if settings:
            z.writestr("Metadata/model_settings.config",
                       '<?xml version="1.0" encoding="UTF-8"?><config><object id="2"><metadata key="name" value="Servo bracket"/>'
                       '<metadata key="wall_loops" value="4"/><metadata key="sparse_infill_density" value="30%"/>'
                       '<part id="2" subtype="normal_part"><metadata key="name" value="Servo bracket"/></part></object></config>')
            z.writestr("Metadata/layer_config_ranges.xml",
                       '<?xml version="1.0" encoding="UTF-8"?><objects><object id="1"><range min_z="0" max_z="60">'
                       '<option opt_key="extruder">0</option><option opt_key="wall_loops">4</option>'
                       '<option opt_key="layer_height">0.2</option></range></object></objects>')
    return path


class ModelFileTests(TempDirCase):
    """A 3MF from a CAD program holds no slicer project."""

    def test_what_the_file_sets_is_listed(self):
        self.assertEqual(bambu_slice.model_only_settings(make_model_file(self.path("m.3mf"))),
                         ["Servo bracket: layer_height 0.2, sparse_infill_density 30%, wall_loops 4"])
        self.assertEqual(bambu_slice.model_only_settings(make_model_file(self.path("bare.3mf"), settings=False)), [])

    def test_a_project_and_a_file_that_is_no_3mf_are_left_to_the_project_reader(self):
        make_project(self.path("p.3mf"))
        self.assertIsNone(bambu_slice.model_only_settings(self.path("p.3mf")))
        self.assertIsNone(bambu_slice.model_only_settings(ascii_cube(self.path("cube.stl"))))
        self.assertIsNone(bambu_slice.model_only_settings(self.path("missing.3mf")))


class SliceJobTests(TempDirCase):
    """The whole flow against the stand-in slicer."""

    def setUp(self):
        super(SliceJobTests, self).setUp()
        self.machine = self.profile("machine", PRINTER, "machine.json")
        self.process = self.profile("process", PROCESS, "process.json", [("wall_loops", "4")])
        self.white = self.profile("filament", FILAMENT, "white.json", colour="#FFFFFF")
        self.black = self.profile("filament", FILAMENT, "black.json",
                                  [("filament_max_volumetric_speed", "5")], colour="#000000")
        self.cube = ascii_cube(self.path("cube.stl"))
        self.out = self.path("result.gcode.3mf")
        self.work = self.path("work")
        self.record = self.path("runs.jsonl")
        self.saved = dict((k, os.environ.get(k)) for k in
                          ("FAKE_SLICER_RECORD", "FAKE_SLICER_FAIL", bambu_presets.APP_ENV))
        self.addCleanup(self.restore_environment)
        os.environ["FAKE_SLICER_RECORD"] = self.record
        os.environ.pop("FAKE_SLICER_FAIL", None)
        os.environ.pop(bambu_presets.APP_ENV, None)

    def restore_environment(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def fake_app(self):
        if os.name == "nt":
            self.skipTest("the stand-in slicer is a script with a #! line")
        path = self.path("fake_slicer")
        with open(path, "w") as fh:
            fh.write(FAKE_SLICER % {"python": sys.executable})
        os.chmod(path, 0o755)
        return path

    def argv(self, *extra):
        return ["--machine", self.machine, "--process", self.process, "--out", self.out,
                "--bed-type", "Textured PEI Plate", "--presets", self.live,
                "--keep-work", self.work] + list(extra)

    def runs(self):
        with open(self.record) as fh:
            return [json.loads(line) for line in fh]

    def test_a_model_file_from_a_cad_program(self):
        model = make_model_file(self.path("bracket.3mf"))
        with open(model, "rb") as fh:
            before = fh.read()
        said = []
        args = bambu_slice.build_parser().parse_args(self.argv("--filaments", self.white, "--project", model, "--nozzle-map", "1",
                                                               "--app", self.fake_app()))
        bambu_slice.slice_job(args, say=said.append)
        text = "\n".join(said)
        self.assertIn("bracket.3mf is a model file with no slicer project in it, so the profiles given apply", text)
        self.assertIn("the file's own settings win over the process profile for Servo bracket: layer_height 0.2", text)
        self.assertTrue(os.path.isfile(self.out))
        self.assertIn("--load-settings", self.runs()[0]["args"])
        with open(model, "rb") as fh:
            self.assertEqual(fh.read(), before)

    def test_missing_application_is_reported_clearly(self):
        missing = self.path("no", "such", "BambuStudio")
        code, _, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--nozzle-map", "1", "--app", missing))
        self.assertEqual(code, 1)
        self.assertIn("Bambu Studio was not found", stderr)
        self.assertIn(missing, stderr)
        self.assertFalse(os.path.exists(self.out))
        with self.assertRaises(bambu_presets.PresetError) as caught:
            bambu_presets.find_app(missing)
        self.assertIn("--app", str(caught.exception))

    def test_bed_type_is_required(self):
        code, _, stderr = run_cli(bambu_slice, [
            "--machine", self.machine, "--process", self.process, "--filaments", self.white,
            "--stl", self.cube, "--out", self.out])
        self.assertEqual(code, 2)
        self.assertIn("--bed-type", stderr)

    def test_two_nozzle_printer_needs_a_map(self):
        code, _, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--app", self.fake_app()))
        self.assertEqual(code, 1)
        self.assertIn("--nozzle-map", stderr)
        self.assertFalse(os.path.exists(self.record))       # the slicer was never started
        code, _, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--nozzle-map", "1", "1",
            "--app", self.fake_app()))
        self.assertEqual(code, 1)
        self.assertIn("1 filament slots", stderr)

    def test_pins_and_slices_again_when_the_slicer_chose_another_nozzle(self):
        here = os.getcwd()
        code, stdout, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--nozzle-map", "1",
            "--app", self.fake_app()))
        self.assertEqual(code, 0, stderr)
        runs = self.runs()
        self.assertEqual(len(runs), 2)
        for run in runs:
            self.assertIn("--slice", run["args"])
            self.assertTrue(os.path.realpath(run["cwd"]).startswith(os.path.realpath(self.work)))
        self.assertIn("--load-assemble-list", runs[0]["args"])
        self.assertEqual(runs[1]["args"][-1], os.path.join(self.work, "input_pinned.3mf"))
        self.assertIn("--arrange", runs[1]["args"])
        self.assertFalse(os.path.exists(os.path.join(here, "result.json")))
        self.assertTrue(os.path.isfile(os.path.join(self.work, "first", "result.json")))
        self.assertTrue(os.path.isfile(os.path.join(self.work, "slice.log")))

        data = bambu_project.info(self.out)
        self.assertEqual(data["nozzle_map"]["project_settings"], {"mode": "Manual", "map": ["1"]})
        self.assertEqual(data["nozzle_map"]["plates"]["1"], {"mode": "Manual", "map": ["1"]})
        self.assertEqual(data["nozzle_map"]["slice_information"], {"1": ["1"]})
        self.assertEqual(data["changed_settings"]["raw"], ["wall_loops", "", ""])
        self.assertEqual(data["objects"][0]["filament"], 1)             # written at object level
        self.assertTrue(data["cached_slice"])
        self.assertIn("slicer runs: 2", stdout)
        self.assertIn("1m 40s, 3.5 g, 100 layers", stdout)
        self.assertIn("the first slice used plate 1: 2", stdout)
        self.assertIn("process:    wall_loops", stdout)

    def test_auto_keeps_and_pins_the_slicers_choice(self):
        code, stdout, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--nozzle-map", "auto",
            "--app", self.fake_app()))
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(self.runs()), 1)
        data = bambu_project.info(self.out)
        self.assertEqual(data["nozzle_map"]["project_settings"], {"mode": "Manual", "map": ["2"]})
        self.assertEqual(data["nozzle_map"]["slice_information"], {"1": ["2"]})
        self.assertEqual(data["objects"][0]["filament"], 1)             # written at object level
        self.assertIn("asked for auto", stdout)

    def test_two_filaments_and_an_existing_project(self):
        first = self.path("first.gcode.3mf")
        code, _, stderr = run_cli(bambu_slice, [
            "--machine", self.machine, "--process", self.process, "--out", first,
            "--bed-type", "Textured PEI Plate", "--presets", self.live,
            "--filaments", self.white, self.black, "--stl", self.cube + ":1", self.cube + ":2",
            "--nozzle-map", "1", "1", "--app", self.fake_app()])
        self.assertEqual(code, 0, stderr)
        self.assertIn("filament 2 is loaded but no sliced plate uses it", stderr)   # the stand-in uses one only
        self.assertEqual(bambu_project.info(first)["changed_settings"]["raw"],
                         ["wall_loops", "", "filament_max_volumetric_speed", ""])
        # the result is a project with a cached slice and a pinned map: slicing it again as a
        # project must drop the cache first, or the stand-in (like the slicer) keeps the old map
        os.remove(self.record)
        code, stdout, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, self.black, "--project", first, "--nozzle-map", "1", "1",
            "--app", self.fake_app()))
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(self.runs()), 1)                           # the pinned map held
        self.assertEqual(bambu_project.info(self.out)["nozzle_map"]["slice_information"], {"1": ["1", "1"]})
        code, _, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--project", first, "--nozzle-map", "1",
            "--app", self.fake_app()))
        self.assertEqual(code, 1)
        self.assertIn("2 filament slots and only 1", stderr)

    def test_failure_names_the_log_and_the_slicers_own_error(self):
        os.environ["FAKE_SLICER_FAIL"] = "1"
        code, _, stderr = run_cli(bambu_slice, self.argv(
            "--filaments", self.white, "--stl", self.cube, "--nozzle-map", "1",
            "--app", self.fake_app()))
        self.assertEqual(code, 1)
        self.assertIn("pretend failure", stderr)
        self.assertIn("return_code -100", stderr)
        self.assertIn(os.path.join(self.work, "slice.log"), stderr)
        self.assertFalse(os.path.exists(self.out))
        with open(os.path.join(self.work, "slice.log")) as fh:
            self.assertIn("pretend log line", fh.read())

    def test_unflattened_profile_stops_before_the_slicer(self):
        stock = os.path.join(self.live, "BBL", "process", PROCESS + ".json")
        code, _, stderr = run_cli(bambu_slice, [
            "--machine", self.machine, "--process", stock, "--filaments", self.white,
            "--stl", self.cube, "--out", self.out, "--bed-type", "Textured PEI Plate",
            "--nozzle-map", "1", "--presets", self.live, "--app", self.fake_app()])
        self.assertEqual(code, 1)
        self.assertIn("flattened", stderr)
        self.assertFalse(os.path.exists(self.record))


if __name__ == "__main__":
    unittest.main()
