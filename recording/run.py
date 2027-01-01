"""Records spoken meditation lines with VoxCPM2 and checks each one by transcribing it.
usage: run.py <job> <shard> <shards>   (job is a key of VOICES; lines come from lines/<job>.txt as id|text)
Each line is recorded again with another seed when the transcription differs too much; the best try is kept."""
import json, os, re, subprocess, sys, time, unicodedata
import numpy as np, soundfile as sf, torch
from scipy.signal import butter, sosfilt, oaconvolve, resample_poly
from soft import finish as soft_finish
HERE = os.path.dirname(os.path.abspath(__file__))
VOICES = {
    'fr': dict(ref='fr', lang='fr', seedline='Tu es au bout de ta journée. Peut-être qu\'elle était belle. Peut-être qu\'elle était longue, et un peu trop remplie. Dans tous les cas, elle est finie maintenant.'),
    'es': dict(ref='es', lang='es', prompt="Has llegado al final del día. Quizá hoy fue un buen día. Quizá fue largo, y un poco pesado. Sea como sea, ya ha terminado, y nadie te pide nada más."),
    'de': dict(ref='de2', lang='de', soft=True, prompt="Du hast es bis ans Ende des Tages geschafft. Vielleicht war es ein guter Tag. Vielleicht war er lang, und ein bisschen zu viel. So oder so, er ist jetzt vorbei."),
    'ar-m': dict(ref='eg', lang='ar', tempo=.72, prompt="أهو اليوم خلص خلاص. يمكن يومك كان حلو، ويمكن كان طويل وتعبك شوية. المهم إنه عدّى، ومحدّش مستني منك حاجة دلوقتي. خد نفس بالراحة من مناخيرك."),
}
VOICES['ar-f'] = VOICES['ar-m']
NUM = {'fr': 'un deux trois quatre cinq six sept huit neuf dix', 'es': 'uno dos tres cuatro cinco seis siete ocho nueve diez',
       'de': 'eins zwei drei vier fünf sechs sieben acht neun zehn', 'ar': 'واحد اتنين تلاتة اربعة خمسة ستة سبعة تمانية تسعة عشرة'}


def norm(t, lang):
    t = unicodedata.normalize('NFKD', t.lower().replace('œ', 'oe').replace('ß', 'ss'))
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = re.sub('[إأآٱ]', 'ا', t).replace('ى', 'ي').replace('ة', 'ه').replace('ـ', '')
    w = re.sub(r'[^\w\s]', ' ', t).split()
    n = {str(i + 1): norm(x, None) for i, x in enumerate(NUM[lang].split())} if lang else {}
    return ''.join(n.get(x, x) for x in w)


def distance(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def accent_ear():
    """returns f(24 kHz speech at natural speed) -> how Egyptian it sounds, 0 to 1"""
    from transformers import AutoFeatureExtractor, AutoModelForAudioClassification
    name = 'badrex/mms-300m-arabic-dialect-identifier'
    m, f = AutoModelForAudioClassification.from_pretrained(name).eval(), AutoFeatureExtractor.from_pretrained(name)
    i = next(i for i, l in m.config.id2label.items() if l == 'Egyptian')

    def score(x):
        with torch.inference_mode():
            return float(m(**f(resample_poly(x, 2, 3)[:160000].astype('f4'), sampling_rate=16000, return_tensors='pt')).logits.softmax(-1)[0][int(i)])
    return score


rng = np.random.default_rng(1)
n = int(1.4 * 24000)
IR = sosfilt(butter(2, [200, 3500], 'bandpass', fs=24000, output='sos'), rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / 24000 / 1.4))
IR /= np.sqrt((IR ** 2).sum())


def finish(x, sr):
    """trim, then the same warmth, light room and loudness as the app's English clips"""
    x = resample_poly(x, 1, sr // 24000)
    i = np.where(abs(x) > .02 * abs(x).max())[0]
    x = x[max(0, i[0] - 900):i[-1] + 3000].copy()
    x[:480] *= np.linspace(0, 1, 480)
    x[-1900:] *= np.linspace(1, 0, 1900)
    x = np.concatenate([x, np.zeros(9600)])
    x = sosfilt(butter(2, 70, 'highpass', fs=24000, output='sos'), x)
    x = x + .25 * sosfilt(butter(1, 220, 'lowpass', fs=24000, output='sos'), x)
    x = x + .07 * oaconvolve(x, IR)[:len(x)]
    loud = abs(x) > .02 * abs(x).max()
    x *= 10 ** (-17.5 / 20) / np.sqrt((x[loud] ** 2).mean())
    return np.where(abs(x) > .6, np.sign(x) * (.6 + .35 * np.tanh((abs(x) - .6) / .35)), x)


def main():
    job, shard, shards = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    # "<key>+redo" records the lines listed in redo/<key>.txt again with new seeds and keeps a take only when it beats the old one
    redo = job.endswith('+redo')
    # "<key>+accent" does the same for the lines in accent/<key>.txt (id, old accent score) that don't sound Egyptian
    accent = job.endswith('+accent')
    job = job.removesuffix('+redo').removesuffix('+accent')
    v = VOICES[job]
    out = f'{HERE}/out/{job}'
    os.makedirs(out, exist_ok=True)
    lines = [l.rstrip('\n').split('|', 1) for l in open(f'{HERE}/lines/{job}.txt', encoding='utf8') if '|' in l]
    done = {}
    for f in sorted(os.listdir(out)):  # zredo-*.json last, so a redone line wins
        if f.endswith('.json'):
            done.update(json.load(open(f'{out}/{f}', encoding='utf8')))
    # long lines first, dealt out like cards, so every shard gets a similar amount of speech;
    # dealt before leaving out finished lines, so parts that start later never overlap
    lines = sorted(lines, key=lambda l: (-len(l[1]), l[0]))[shard::shards]
    if accent:
        old = {k: float(a) for k, a in (l.split() for l in open(f'{HERE}/accent/{job}.txt'))}
        every = dict(l.rstrip('\n').split('|', 1) for l in open(f'{HERE}/lines/{job}.txt', encoding='utf8') if '|' in l)
        lines, egyptian = [(k, every[k]) for k in old][shard::shards], accent_ear()
    elif redo:
        want_again = open(f'{HERE}/redo/{job}.txt', encoding='utf8').read().split()
        every = dict(l.rstrip('\n').split('|', 1) for l in open(f'{HERE}/lines/{job}.txt', encoding='utf8') if '|' in l)
        lines = [(k, every[k]) for k in want_again][shard::shards]
    else:
        lines = [(k, t) for k, t in lines if done.get(k, {}).get('text') != t]
    from voxcpm import VoxCPM
    from faster_whisper import WhisperModel
    m = VoxCPM(os.environ['VOX'], zipenhancer_model_path=None, enable_denoiser=False, optimize=False, device='cpu')
    if os.environ.get('FLOAT32'):
        m.tts_model.config.dtype = 'float32'
        m.tts_model.float()
        m.tts_model.base_lm.setup_cache(1, m.tts_model.config.max_length, 'cpu', torch.float32)
        m.tts_model.residual_lm.setup_cache(1, m.tts_model.config.max_length, 'cpu', torch.float32)
    vae, cache = m.tts_model.audio_vae, {}
    encode = vae.encode

    def encode_once(a, sr):
        k = (a.shape, float(a.abs().sum()))
        if k not in cache:
            cache[k] = encode(a, sr)
        return cache[k].clone()
    vae.encode = encode_once
    ear = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')
    ref = f"{HERE}/ref/{v['ref']}.wav"
    kw = dict(reference_wav_path=ref)
    if v.get('prompt'):
        kw.update(prompt_wav_path=ref, prompt_text=v['prompt'])
    log, sr = {}, m.tts_model.sample_rate
    short = None
    if v.get('seedline'):  # short lines continue from one long line in the same voice, or they sound English
        for seed in range(1, 7):
            torch.manual_seed(seed)
            a = np.asarray(m.generate(text=v['seedline'], inference_timesteps=10, **kw), 'f4')
            heard = ' '.join(s.text for s in ear.transcribe(resample_poly(a, 1, sr // 16000).astype('f4'), language=v['lang'])[0])
            print('seed line', seed, heard, flush=True)
            if distance(norm(v['seedline'], v['lang']), norm(heard, v['lang'])) <= 3:
                break
        sf.write('/tmp/seed.wav', a, sr)
        short = dict(reference_wav_path=ref, prompt_wav_path='/tmp/seed.wav', prompt_text=v['seedline'])
    start, limit = time.time(), float(os.environ.get('LIMIT_MIN', 330)) * 60
    for k, text in lines:
        if time.time() - start > limit:
            print('time is up; run again for the rest')
            break
        best = None
        want = norm(text, v['lang'])
        for seed in (range(5, 17) if redo else range(20, 26) if accent else (1, 2, 3, 4)):
            torch.manual_seed(seed)
            t = time.time()
            a = np.asarray(m.generate(text=text, inference_timesteps=10, **(short if short and len(text) < 60 else kw)), 'f4')
            took = time.time() - t
            x = resample_poly(soft_finish(a), 1, 2) if v.get('soft') else finish(a, sr)
            heard = ' '.join(s.text for s in ear.transcribe(resample_poly(x, 2, 3).astype('f4'), language=v['lang'], beam_size=2, condition_on_previous_text=False)[0]).strip()
            wrong = distance(want, norm(heard, v['lang'])) / max(1, len(want))
            pace = len(a) / sr / max(1, len(want))
            # far too slow or fast for its length means repeated or skipped speech
            score = wrong + (.3 if len(want) > 15 and not .035 < pace < (.21 if v.get('soft') else .17) else 0)
            if accent:
                near = egyptian(x)
                score += .4 * (1 - near)
                print(k, 'seed', seed, 'egyptian', round(near, 2), flush=True)
            print(k, 'seed', seed, 'wrong', round(wrong, 3), 'speech', round(len(a) / sr, 1), 'took', round(took, 1), '|', heard, flush=True)
            if best is None or score < best[0]:
                best = (score, x, heard, seed, wrong)
            if score <= (.1 if accent else .0 if redo else .05 if len(want) > 15 else .2):
                break
        _, x, heard, seed, wrong = best
        if redo and wrong >= done.get(k, {}).get('wrong', 9):
            print(k, 'old take stays')
            continue
        if accent and best[0] >= done[k]['wrong'] + .4 * (1 - old[k]):
            print(k, 'old take stays')
            continue
        af = ['-af', f"atempo={v['tempo']}"] if v.get('tempo') else []
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', '-', *af, '-c:a', 'aac', '-b:a', '56k', '-movflags', '+faststart', f'{out}/{k}.m4a'], input=x.astype('f4').tobytes(), check=True)
        log[k] = dict(text=text, heard=heard, wrong=round(wrong, 3), seed=seed, sec=round(len(x) / 24000 / v.get('tempo', 1), 2))
        json.dump(log, open(f'{out}/{"zredo" if redo or accent else "log"}-{shard}-{os.environ.get("GITHUB_RUN_ID", "local")}.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
