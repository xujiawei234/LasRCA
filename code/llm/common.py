import os
import pickle
from openai import OpenAI
import time

k = 0

# ==================== 修改部分开始 ====================
# 填入你的豆包 API Key
DOUBAO_API_KEY = "your_doubao_api_key_here"   # <--- 请替换为真实 Key
DOUBAO_BASE_URL = "https://api.doubao.com/v1"  # 豆包 API 端点
DOUBAO_MODEL = "doubao-pro-32k"               # 可选: doubao-lite-32k 等

client = OpenAI(
    api_key=DOUBAO_API_KEY,
    base_url=DOUBAO_BASE_URL
)
# ==================== 修改部分结束 ====================

def find_strings_with_prefix(strings, prefix):
    return [s for s in strings if s.startswith(prefix)]

def generate_gpt_query(custom_id, content):
    return {
        "custom_id": f'{custom_id}',
        "method": "POST",
        "url": "/v1/chat/completions",           # 此路径会拼接到 base_url 后面
        "body": {
            "model": DOUBAO_MODEL,               # 使用豆包模型
            "messages": [{"role": "system", "content": "You are a helpful assistant."},
                         {"role": "user", "content": content}],
            "max_tokens": 1000
        }
    }

# 以下原代码保持不变
base_path = '/workspace/project/working/2024/LasRCA/temp_data/A'
ent_count_dict = {'node': 0, 'service': 0, 'pod': 0}
ent_pair_dict = {'node': (0, 6), 'service': (6, 16), 'pod': (16, 56)}
ent_files = {'node': ['cpu', 'disk', 'memory'], 'pod': ['cpu', 'disk', 'memory', 'network', 'process']}
with open(f'{base_path}/selected_samples/selected_samples_k_{k}.pkl', 'rb') as pkl_reader:
    selected_samples = pickle.load(pkl_reader)
for sample in selected_samples:
    for i in range(len(sample['ent_indices'])):
        for ent_type, ent_pair in ent_pair_dict.items():
            if ent_pair[0] <= sample['ent_indices'][i] < ent_pair[1]:
                ent_count_dict[ent_type] += 1

prompt_base_path = f'{base_path}/llm/prompts/iteration-{k}'
os.makedirs(prompt_base_path, exist_ok=True)
response_base_path = f'{base_path}/llm/response/iteration-{k}'
os.makedirs(response_base_path, exist_ok=True)