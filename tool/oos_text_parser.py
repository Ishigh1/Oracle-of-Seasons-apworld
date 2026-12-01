import json
import os

from settings import get_settings
from worlds.tloz_oos.common.patching.RomData import RomData
from worlds.tloz_oos.common.patching.text import text_offset_split_index_seasons
from worlds.tloz_oos.common.patching.text.decoding import decode_text, parse_all_texts, parse_text_dict
from worlds.tloz_oos.common.patching.text.encoding import build_compact_table, encode_text_data
from worlds.tloz_oos.common.patching.text.encoding_without_dict import Encoder
from worlds.tloz_oos.common.patching.text.rom_writer import write_text_data_with_dict, write_text_data_without_dict

if __name__ == "__main__":
    if not os.path.isdir("output"):
        os.mkdir("output")

    # Decode text from rom
    file_name = get_settings()["tloz_oos_options"]["rom_file"]
    rom = RomData(bytes(open(file_name, "rb").read()))
    dict_seasons = parse_text_dict(rom, True)
    texts = parse_all_texts(rom, dict_seasons, True)

    # See decoded texts in output
    with open("output/seasons_text_dict.json", "w+", encoding="utf-8") as f:
        json.dump(dict_seasons, f, ensure_ascii=False, indent=4)

    with open("output/seasons_text.json", "w+", encoding="utf-8") as f:
        json.dump(texts, f, ensure_ascii=False, indent=4)

    # Test encoding+decoding gives the same texts in all strings
    encoded_dict1 = encode_text_data(dict_seasons)
    for key in dict_seasons:
        fake_rom = RomData(encoded_dict1[key])
        assert decode_text(fake_rom, 0) == dict_seasons[key], (decode_text(fake_rom, 0), dict_seasons[0])

    encoded_dict2 = encode_text_data(texts, dict_seasons)
    for key in texts:
        fake_rom = RomData(encoded_dict2[key])
        assert decode_text(fake_rom, 0, dict_seasons) == texts[key], (
            decode_text(fake_rom, 0, dict_seasons),
            texts[key],
        )

    # Verify write_text_data_with_dict can be decoded into the original data
    write_text_data_with_dict(rom, dict_seasons, texts, True)

    dict_seasons2 = parse_text_dict(rom, True)

    for key in dict_seasons:
        assert dict_seasons2[key] == dict_seasons[key], (dict_seasons2[key], dict_seasons[key])

    text2 = parse_all_texts(rom, dict_seasons2, True)

    for key in text2:
        assert text2[key] == texts[key], (text2[key], texts[key])

    # Check compression without using vanilla dict is at least as good
    dict1 = {}
    dict2 = {}
    for key, text in texts.items():
        if int(key[3:5], 16) < text_offset_split_index_seasons - 4:
            dict1[key] = text
        else:
            dict2[key] = text

    encoded_dict1 = encode_text_data(dict1, dict_seasons)
    encoded_dict1.update(encode_text_data(dict_seasons))
    encoded_dict2 = encode_text_data(dict2, dict_seasons)
    compact_table1 = build_compact_table(encoded_dict1).blob
    compact_table2 = build_compact_table(encoded_dict2).blob
    encoded_size_with_dict = len(compact_table1) + len(compact_table2)

    encoded_text_data1, encoded_text_data2 = Encoder(dict1, dict2).encode_text()
    encoded_size_without_dict = len(encoded_text_data1.blob) + len(encoded_text_data2.blob)
    assert encoded_size_without_dict <= encoded_size_with_dict, (
        f"Lacking {encoded_size_without_dict - encoded_size_with_dict} bytes of compression"
    )

    # Verify write_text_data_without_dict can be decoded into the original data
    write_text_data_without_dict(rom, texts, True)

    dict_seasons3 = parse_text_dict(rom, True)
    # Not checking the dict here, since it's now a different one
    text3 = parse_all_texts(rom, dict_seasons3, True)

    for key in text3:
        assert text3[key] == texts[key], (text3[key], texts[key])
