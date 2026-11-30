# SPDX-License-Identifier: Apache-2.0
"""Run three local oMLX Ling text/vision checks without personal image files."""
import argparse
import base64
import json
import os
import re
import struct
from urllib.request import Request, urlopen
import zlib


def image(rgb):
    width = height = 128

    def chunk(kind, payload):
        data = kind + payload
        return struct.pack('>I', len(payload)) + data + struct.pack('>I', zlib.crc32(data))

    raw = (b'\0' + bytes(rgb) * width) * height
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    return {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(png).decode()}}


def text(question):
    return {'type': 'text', 'text': question}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=11384)
    p.add_argument('--model', default='Ling-3.2-Air-MLX-oQ3e')
    args = p.parse_args()
    url = f'http://127.0.0.1:{args.port}/v1/chat/completions'
    headers = {'Content-Type': 'application/json'}
    if token := os.getenv('OMLX_VGLIM_TEST_KEY'):
        headers['Authorization'] = 'Bearer ' + token
    red, blue = image((255, 0, 0)), image((0, 0, 255))
    cases = (
        ('text', 'Reply with only the number: what is 2 + 2?', r'^\s*4\s*[.!]?\s*$'),
        ('one-image', [red, text('What color is this image? Reply in English with just the color.')], r'\bred\b'),
        ('two-images', [red, text('Compare the first image with the next one.'), blue,
                        text('Give the two colors in order, in English.')], r'\bred\b[\s\S]*\bblue\b'),
    )
    for name, content, expected in cases:
        body = {'model':args.model, 'messages':[{'role':'user','content':content}], 'max_tokens':128,
                'temperature':0, 'chat_template_kwargs':{'enable_thinking':False}}
        with urlopen(Request(url, json.dumps(body).encode(), headers), timeout=420) as f:
            result = json.load(f)
        c = result['choices'][0]
        response = c['message'].get('content') or ''
        if c['finish_reason'] != 'stop' or not re.search(expected, response, re.I):
            raise SystemExit(f'{name}: failed: {c["finish_reason"]}, {response!r}')
        print(json.dumps({'case':name,'model':result['model'],'reply':response,
                          'completion_tokens':result['usage']['completion_tokens']}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
