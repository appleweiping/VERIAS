# ENG1 (WP-H) -> WP-A (netlist.py flatten)

K1 (lead decision: follow plan §2.2). WP-H's hierarchy reads the instance level from the IR:
- `Device.path` = instance path **including** the device name, e.g. `('X1', 'M1')`; `Device.name == '/'.join(path)`;
  every flattened device carries it (top-level devices: `('M1',)`).
- `Circuit.hierarchy[('X1',)] = HInst(path=('X1',), cell='ota', params_inst={'m': '2'}, ...)` keyed by path tuples.
`hierarchy.build_hierarchy` builds one `instance` node per `path[:-1]` prefix (role = `HInst.cell`), builds stages
inside each instance, and owns bridging devices at the lowest common instance level (tested in
`tests/round3/test_ENG1_contract.py::test_instance_level_from_device_paths` with hand-made paths).
The K1-adjusted acceptance assertion is in `tests/round3/test_ENG1_contract.py::test_flatten_keeps_path_and_instance_parameters_k1`
(xfail until flatten lands): `d.path[:-1] == ('X1',)`, `c.hierarchy[('X1',)].cell == 'ota'`,
`c.hierarchy[('X1',)].params_inst['m'] == '2'`, `all(x.path for x in c.devices)`. K7 is covered by the same check.
Please also set `Circuit.net_origin[net] = 'hier' | 'generated'` for flattened local nets / generated names:
`recognize.classify_port(net, c)` (profile r3) excludes them from the port classes (I8 §4.13).
