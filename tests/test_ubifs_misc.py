import io
from types import SimpleNamespace

import pytest

from ubireader.ubifs.defines import (
    UBIFS_BLOCK_SIZE,
    UBIFS_COMPR_NONE,
    UBIFS_DATA_KEY,
    UBIFS_S_KEY_BLOCK_BITS,
)
from ubireader.ubifs.misc import process_reg_file


def extract(blocks, size):
    """Run process_reg_file over uncompressed data nodes of {block number: data}."""
    image = bytearray()
    data_nodes = []
    for block, data in blocks.items():
        data_nodes.append(SimpleNamespace(
            key={'ino_num': 65, 'khash': (UBIFS_DATA_KEY << UBIFS_S_KEY_BLOCK_BITS) + block},
            compr_type=UBIFS_COMPR_NONE,
            offset=len(image),
            compr_len=len(data),
            size=len(data),
        ))
        image += data

    ubifs = SimpleNamespace(file=io.BytesIO(bytes(image)), master_key=None)
    inode = {'ino': SimpleNamespace(size=size, key={'ino_num': 65}), 'data': data_nodes}
    return process_reg_file(ubifs, inode, 'file', {65: inode})


FULL = b'B' * UBIFS_BLOCK_SIZE


@pytest.mark.parametrize(
    "blocks, size",
    [
        ({0: FULL, 1: b'tail'}, UBIFS_BLOCK_SIZE + 4),
        ({1: FULL}, 2 * UBIFS_BLOCK_SIZE),
        ({0: b'head', 1: FULL}, 2 * UBIFS_BLOCK_SIZE),
        ({0: b'head', 3: b'tail'}, 3 * UBIFS_BLOCK_SIZE + 4),
        ({0: b'head'}, 2 * UBIFS_BLOCK_SIZE),
    ],
)
def test_process_reg_file_places_blocks_by_number(blocks, size):
    expected = bytearray(size)
    for block, data in blocks.items():
        start = block * UBIFS_BLOCK_SIZE
        expected[start:start + len(data)] = data

    assert extract(blocks, size) == bytes(expected)
