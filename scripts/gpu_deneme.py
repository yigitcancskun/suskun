"""A1 GPU denemesi: Turbo bir FLEURS klibini float16 ile çözer, GPU belleğini ölçer."""

import io
import os
import sys
import threading
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(KOK / "models" / "hf"))

MODEL = ("dropbox-dash/faster-whisper-large-v3-turbo", "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf")
FLEURS = ("google/fleurs", "70bb2e84b976b7e960aa89f1c648e09c59f894dd")


def cuda_dll_yollarini_ekle() -> None:
    """Windows'ta pip ile gelen cuBLAS ve cuDNN DLL'leri PATH'e eklenmeden bulunmuyor."""
    paketler = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    ekler = [str(paketler / ad / "bin") for ad in ("cublas", "cudnn")]
    os.environ["PATH"] = os.pathsep.join(ekler + [os.environ["PATH"]])


class BellekIzleyici:
    """Kartın toplam kullanımını örnekler (WDDM süreç başına bellek bildirmiyor olabilir)."""

    def __init__(self):
        import pynvml

        self.nvml = pynvml
        pynvml.nvmlInit()
        self.kart = pynvml.nvmlDeviceGetHandleByIndex(0)
        self.tepe = self.simdi()
        self.dur = threading.Event()
        self.is_parcacigi = threading.Thread(target=self._ornekle, daemon=True)
        self.is_parcacigi.start()

    def simdi(self) -> float:
        return self.nvml.nvmlDeviceGetMemoryInfo(self.kart).used / 2**20

    def surec(self):
        for p in self.nvml.nvmlDeviceGetComputeRunningProcesses(self.kart):
            if p.pid == os.getpid():
                return None if p.usedGpuMemory is None else p.usedGpuMemory / 2**20
        return "süreç listede yok"

    def _ornekle(self):
        while not self.dur.wait(0.02):
            self.tepe = max(self.tepe, self.simdi())


def main() -> None:
    import pyarrow.parquet as pq
    import soundfile as sf
    from huggingface_hub import snapshot_download

    model_klasoru = snapshot_download(
        MODEL[0], revision=MODEL[1], local_dir=KOK / "models" / "turbo"
    )
    fleurs = Path(
        snapshot_download(
            FLEURS[0],
            repo_type="dataset",
            revision=FLEURS[1],
            local_dir=KOK / "data" / "ham" / "fleurs",
            allow_patterns=["parquet-data/tr_tr/validation*"],
        )
    )
    parquet = min(fleurs.glob("parquet-data/tr_tr/validation*.parquet"))
    satir = next(pq.ParquetFile(parquet).iter_batches(batch_size=1)).to_pylist()[0]
    ses, hiz = sf.read(io.BytesIO(satir["audio"]["bytes"]), dtype="float32")
    assert hiz == 16000 and ses.ndim == 1, (hiz, ses.shape)

    if "--yol-eklemesiz" not in sys.argv:
        cuda_dll_yollarini_ekle()
    import ctranslate2
    import faster_whisper

    izleyici = BellekIzleyici()
    once = izleyici.tepe
    t0 = time.perf_counter()
    model = faster_whisper.WhisperModel(model_klasoru, device="cuda", compute_type="float16")
    yukleme_s = time.perf_counter() - t0
    yuklu = izleyici.simdi()

    sureler = []
    for _ in range(3):
        t0 = time.perf_counter()
        bolutler, _bilgi = model.transcribe(
            ses,
            language="tr",
            task="transcribe",
            beam_size=5,
            temperature=0,
            condition_on_previous_text=False,
            compression_ratio_threshold=None,
            hallucination_silence_threshold=None,
            no_speech_threshold=None,
            log_prob_threshold=None,
        )
        bolutler = list(bolutler)
        sureler.append(time.perf_counter() - t0)
    surec = izleyici.surec()
    izleyici.dur.set()
    izleyici.is_parcacigi.join()

    print(f"faster-whisper {faster_whisper.__version__}, ctranslate2 {ctranslate2.__version__}")
    print(f"cihaz={model.model.device} hesap_turu={model.model.compute_type}")
    print(f"klip: {parquet.name} id={satir['id']} süre={len(ses) / hiz:.2f} sn")
    print(f"referans: {satir['raw_transcription']}")
    print(f"çıktı:    {''.join(b.text for b in bolutler).strip()}")
    print(f"yükleme {yukleme_s:.2f} sn; çözme (3 tekrar) {[f'{s:.2f}' for s in sureler]} sn")
    print(
        f"GPU MiB (kart toplamı): önce {once:.0f}, model yüklü {yuklu:.0f}, tepe {izleyici.tepe:.0f}"
    )
    print(f"koşunun payı: yükleme +{yuklu - once:.0f}, tepe +{izleyici.tepe - once:.0f} MiB")
    print(f"süreç başına bildirilen bellek: {surec}")


if __name__ == "__main__":
    main()
