"""A hierarchical block frame must not count as an opaque symbol over all of its members."""
from n2s.display import scene_from_drawio, check_lines


def test_reader_uses_original_xml_after_free_annotation_pass():
    from n2s.drawio import read_drawio
    xml = '''<mxfile><diagram><mxGraphModel><root>
    <mxCell id="0"/><mxCell id="1" parent="0"/>
    <mxCell id="note" parent="1" vertex="1" value="Return to parent" style="text;html=0;">
      <mxGeometry x="10" y="20" width="180" height="24" as="geometry"/>
    </mxCell></root></mxGraphModel></diagram></mxfile>'''
    actual = read_drawio(xml, scene=True)
    assert "scene_error" not in actual.meta
    assert actual.meta["scene"].texts[0].id == "note"
    assert actual.meta["scene"].texts[0].geom == (10, 20, 180, 24)


def test_container_interior_does_not_occlude_member_labels():
    xml = '''<mxfile><diagram><mxGraphModel><root>
    <mxCell id="0"/><mxCell id="1" parent="0"/>
    <object id="block" label="input stage" n2s_role="container">
      <mxCell vertex="1" parent="1" style="swimlane;container=1;startSize=20;html=1;n2s=container;">
        <mxGeometry x="0" y="0" width="300" height="200" as="geometry"/>
      </mxCell>
    </object>
    <object id="dev" label="R1&lt;br&gt;1k" n2s_role="device" n2s_name="R1">
      <mxCell vertex="1" parent="block" style="n2s=device;html=1;labelPosition=right;align=left;fontSize=12;">
        <mxGeometry x="80" y="60" width="20" height="60" as="geometry"/>
      </mxCell>
    </object>
    </root></mxGraphModel></diagram></mxfile>'''
    scene = scene_from_drawio(xml)
    assert set(scene.bodies) == {"dev"}
    assert next(t for t in scene.texts if t.id == "block").geom == (0, 0, 300, 20)
    assert all(line.ok for line in check_lines(scene)["dev"])
    assert len(scene.wires) == 2  # frame and header strokes remain obstacles for text collision checks
