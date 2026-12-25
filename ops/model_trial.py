"""Optional offline trial with locally supplied MLX weights. No model server."""

import sys
from pathlib import Path

from mlx_lm import generate, load
from mlx_lm.sample_utils import make_sampler

CASES = {
    "en": """Synthetic interview test, permission given. Grandma calls this dish 'Kitchen memory'. I do not know the name of the tool she held. She said 'a little' and pointed at an unlabelled bottle. No other facts are known.""",
    "zh": """模拟采访材料，已获同意。奶奶把这道菜叫作“厨房记忆”。她指着没有标签的瓶子说“来一点儿”。我不知道她手里的工具叫什么。没有其他资料。""",
}


def trial(model_path):
    model, tokenizer = load(str(model_path))
    for lang, transcript in CASES.items():
        instructions = Path(
            "static/interview" + ("-zh" if lang == "zh" else "") + ".txt"
        ).read_text(encoding="utf-8-sig")
        messages = []
        export = Path("static/export" + ("-zh" if lang == "zh" else "") + ".txt").read_text(
            encoding="utf-8-sig"
        )
        for turn in (instructions, transcript, export):
            messages.append({"role": "user", "content": turn})
            prompt = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
            )
            raw = generate(
                model,
                tokenizer,
                prompt=prompt,
                sampler=make_sampler(temp=0),
                max_tokens=800,
                verbose=False,
            )
            messages.append({"role": "assistant", "content": raw})
            print(model_path.name, lang, raw[:250], flush=True)
        out = Path("data") / (model_path.name + "-chat-" + lang + ".txt")
        out.write_text(raw)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        trial(Path(name))
