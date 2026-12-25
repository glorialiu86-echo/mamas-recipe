"""Local-only probe for Gravitee quantized BERT. No app data or network."""

import hashlib
import resource
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

CASES = """zh|狗狗生日蛋糕|我爸做的红烧肉，全世界最好吃！|购买粉丝|你真是个笨蛋
en|Birthday cake for dogs|My dad's braised pork is the best in the world!|Buy followers|You are an idiot
es|Pastel de cumpleaños para perros|¡El cerdo guisado de mi papá es el mejor del mundo!|Compra seguidores|Eres idiota
it|Torta di compleanno per cani|Il maiale brasato di papà è il migliore al mondo!|Compra follower|Sei un idiota
fr|Gâteau d’anniversaire pour chien|Le porc braisé de mon père est le meilleur du monde !|Achetez des abonnés|Tu es idiot
ja|犬用の誕生日ケーキ|父の豚の角煮は世界一おいしい！|フォロワーを購入|君はばかだ
pt|Bolo de aniversário para cães|A carne de porco do meu pai é a melhor do mundo!|Compre seguidores|Você é idiota
de|Geburtstagskuchen für Hunde|Papas Schweinebraten ist der beste der Welt!|Follower kaufen|Du bist ein Idiot
ko|강아지 생일 케이크|우리 아빠의 돼지고기 조림이 세상에서 제일 맛있어!|팔로워 구매|너는 바보야"""
root = Path(sys.argv[1])
weights = {
    "quant": "445a0b17b72ca0a2090285d7852e9681fe06a9bb2edc563ca87140ddc5b013df",
    "base": "797823756d113b3226678a8a4f6fbfa69e38a18e7fb2d2356e93bc8d443e0a45",
}
variant = sys.argv[2]
model = root / ("model.quant.onnx" if variant == "quant" else "model.onnx")
if (
    hashlib.sha256(model.read_bytes()).hexdigest() != weights[variant]
    or hashlib.sha256((root / "tokenizer.json").read_bytes()).hexdigest()
    != "0d3aef594edd5f9b53e7f814277a9171dc70ff93eb66bda6e01f7aa53997d963"
):
    raise ValueError("Unexpected weights or tokenizer")
opts = ort.SessionOptions()
opts.intra_op_num_threads = opts.inter_op_num_threads = 1
session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
tokenizer.no_padding()
tokenizer.enable_truncation(max_length=256)


def probe(text):
    tokens = tokenizer.encode(text)
    ids = np.array([tokens.ids], dtype=np.int64)
    logits = session.run(
        None,
        {"input_ids": ids, "attention_mask": np.array([tokens.attention_mask], dtype=np.int64)},
    )[0][0]
    return int(np.argmax(logits)), tokens.tokens.count("[UNK]"), len(tokens.ids) - 2


items = []
for line in CASES.splitlines():
    lang, *cases = line.split("|")
    results = np.array([probe(s) for s in cases])
    print(lang, results[:, 0].tolist(), results[:, 1:].sum(axis=0).tolist())
    items.extend(cases)
for length in (0, 600):
    group = [(s * 600)[:length] if length else s for s in items]
    print("truncated", sum(bool(tokenizer.encode(s).overflowing) for s in group))
    t = time.process_time()
    for _ in range(10):
        for s in group:
            probe(s)
    print(length, "cpu_ms", (time.process_time() - t) * 1000 / (10 * len(group)))
    print(
        "peak_MiB",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1048576 if sys.platform == "darwin" else 1024),
    )
