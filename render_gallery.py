import sys, json, time
from multiprocessing import Pool
from pydraw import plot
PROMPTS = [
 "a dog",
 "a black cat on a red car",
 "two dogs under a big tree at sunset",
 "a yellow taxi to the left of a house",
 "three blue balls next to a white dog on the beach",
 "a house with a pine tree in the snow",
 "an orange cat and a bird at night",
 "a puppy next to a house at night",
 "four flowers and a bird",
 "a golden retriever behind a red ball",
 "a cat to the right of a dog",
 "a giraffe next to a tree in autumn",
]
def job(i):
    t = time.time(); img = plot(PROMPTS[i], seed=i); img.save("out/g%02d.png" % i)
    return dict(i=i, prompt=PROMPTS[i], secs=round(time.time() - t, 1), trace=img.trace)
if __name__ == "__main__":
    with Pool(12) as p: res = p.map(job, range(len(PROMPTS)))
    json.dump(res, open("out/gallery.json", "w"), indent=1)
    for r in res: print(r["i"], r["secs"], r["prompt"])
