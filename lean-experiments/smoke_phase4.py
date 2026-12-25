"""Exercise native DeepSeek token boundaries and Lean on a non-study example."""
from phase4 import CPU
from phase4_check import check
from verifier import Pool
import subprocess
cpu = CPU("deepseek")
r = dict(statement="theorem phase4demo (n : ℕ) : n = n := by")
ids = cpu.ids(cpu.prompt(r["statement"]))
assert ids[:2]==[100000,100006] and ids.count(100007)==1
inp = "2\n"+"".join(f"{seed} 128 {len(ids)} "+" ".join(map(str,ids))+"\n" for seed in (1234,4567))
with open("runs/4smoke_decode.log","w") as log:
    data = subprocess.check_output([str(cpu.exe),str(cpu.weights),"2","4"],stderr=log,input=inp,text=True)
with Pool() as pool:
    for line in data.splitlines():
        tokens = list(map(int,line.split()))[1:]
        print(tokens[-1],cpu.tokenizer.decode(tokens,skip_special_tokens=False))
        print(check(pool,cpu,r,tokens)["status"])
