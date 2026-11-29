#!/usr/bin/python3

from struct import pack, unpack, unpack_from

def compress(rows):
  section_mask = 0
  row_masks = bytearray()
  payload = bytearray()
  prev_ints = [[0]*12 for _ in range(4)]
  for sec_idx in range(32):
    sec_row_mask = 0
    sec_payload = bytearray()
    for offset in range(8):
      row = rows[sec_idx*8 + offset]
      row_type = row[5] & 0x03
      if row_type == 0:
        continue
      sec_row_mask |= 1 << offset
      b0 = row[0] | ((row_type & 0x01) << 7)
      b1 = row[1] | (((row_type >> 1) & 0x01) << 7)
      row_flags = 0
      row_vals = bytearray()
      curr_ints = unpack_from("<12H", row, 6)
      prev = prev_ints[row_type]
      for i, curr in enumerate(curr_ints):
        if curr == 0:
          prev[i] = 0
          continue
        delta = (curr - prev[i] + 32768) % 65536 - 32768
        prev[i] = curr
        if delta == 0:
          row_flags |= 1 << (2*i)
        elif -128 <= delta <= 127:
          row_flags |= 2 << (2*i)
          row_vals.append(delta & 0xFF)
        else:
          row_flags |= 3 << (2*i)
          row_vals.extend(pack("<H", curr))
      sec_payload.extend(
        pack("<BB3s3s", b0, b1, row[2:5], row_flags.to_bytes(3, "little"))
      )
      sec_payload.extend(row_vals)
    if sec_row_mask:
      section_mask |= 1 << sec_idx
      row_masks.append(sec_row_mask)
      payload.extend(sec_payload)
  return pack("<I", section_mask) + bytes(row_masks) + bytes(payload)


def decompress(compressed):
  mv = memoryview(compressed)
  (section_mask,) = unpack_from("<I", mv, 0)
  active_sections = bin(section_mask).count("1")
  cursor = 4 + active_sections
  row_masks = mv[4:cursor]
  mask_idx = 0
  empty_row = b"\x00"*30
  output = [empty_row]*256
  prev_ints = [[0]*12 for _ in range(4)]
  for sec_idx in range(32):
    if not (section_mask & (1 << sec_idx)):
      continue
    sec_row_mask = row_masks[mask_idx]
    mask_idx += 1
    base_row_idx = sec_idx * 8
    for offset in range(8):
      if not (sec_row_mask & (1 << offset)):
        continue
      b0, b1 = mv[cursor], mv[cursor + 1]
      row_type = ((b0 & 0x80) >> 7) | (((b1 & 0x80) >> 7) << 1)
      name_bytes = bytes([
        b0 & 0x7F,
        b1 & 0x7F,
        mv[cursor + 2],
        mv[cursor + 3],
        mv[cursor + 4],
      ])
      row_flags = mv[cursor + 5] | (mv[cursor + 6] << 8) | (mv[cursor + 7] << 16)
      cursor += 8
      prev = prev_ints[row_type]
      curr_ints = [0] * 12
      for i in range(12):
        flag = (row_flags >> (2*i)) & 0x03
        if flag == 0:
          curr_ints[i] = 0
        elif flag == 1:
          curr_ints[i] = prev[i]
        elif flag == 2:
          raw_delta = mv[cursor]
          cursor += 1
          delta = raw_delta - 256 if raw_delta >= 128 else raw_delta
          curr_ints[i] = (prev[i] + delta) & 0xFFFF
        elif flag == 3:
          (curr_ints[i],) = unpack_from("<H", mv, cursor)
          cursor += 2
      prev_ints[row_type] = curr_ints
      output[base_row_idx + offset] = (
        name_bytes + bytes([row_type]) + pack("<12H", *curr_ints)
      )
  return output

# --- Example Usage & Verification ---
rows = [pack('<5sB12h', b"\x00\x00\x00\x00\x00", 0, 0,0,0, 0,0,0, 0,0,0, 0,0,0)]*256
rows[1] = b'LOOP \x03\x04CB\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01'
rows[2] = b'TEST1\x02\x13\x01\xa5\xfe\x90\xfe\x83\xfe]\x01\x94\x02\x8f\xfe\xea\xfds\xfd\x13\x01\x97\x00s\x01'
rows[42] = b'BENE \x02\x1d\xff\x92\xfeu\xfd\xf4\x00_\x01\xa3\x01\xf6\x00"\xffX\xfe\x1d\xff\xf2\x01\x87\x02'
rows[43] = b'BIENE\x02\x14\x01\xa7\xfe\x8f\xfe\x81\xfe]\x01\x94\x02\x8e\xfe\xea\xfdr\xfd\x13\x01\x97\x00s\x01'
print(rows[0:3], "\n")
storage = compress(rows)
print(storage, "\n")
restored = decompress(storage)
print(restored[0:3])
assert rows == restored, "Mismatch after decompression!"
print(f"Compressed size: {len(storage)} bytes")
