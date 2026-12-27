# /// script
# requires-python = ">=3.10"
# dependencies = ["pysam"]
# ///
"""Does the Denisova 3 genome carry the broken human copy of the hair keratin gene KRT41P?

Run: uv run scripts/check_hair_gene.py   (reads a few kilobytes over the network)

Living humans have a stop codon (TGA) in exon 4 where chimpanzees and gorillas have CGA
(Winter et al. 2001). The gene is on the minus strand, so the stop reads T to A on the plus
strand: an A at this position is the broken copy and a G is the working one.
"""
import json
import urllib.request

import pysam

CHROM, HG19, GRCH38 = "17", 39564487, 41408235
VCF = "http://ftp.eva.mpg.de/neandertal/Vindija/VCF/Denisova/chr17_mq25_mapab100.vcf.gz"
API = "https://rest.ensembl.org/alignment/region/homo_sapiens/{}:{}-{}?method=LASTZ_NET;species_set=homo_sapiens;species_set={};aligned=1"
COMPLEMENT = str.maketrans("ACGT", "TGCA")


def codon(species: str) -> str:
    """The codon at the human stop, read along the gene."""
    url = API.format(CHROM, GRCH38 - 30, GRCH38 + 30, species)
    request = urllib.request.Request(url, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        rows = {r["species"]: r for r in json.load(reply)[0]["alignments"]}
    human = rows["homo_sapiens"]
    assert human["strand"] in (1, -1)
    at, bases = human["start"] if human["strand"] == 1 else human["end"], {}
    for h, other in zip(human["seq"], rows[species]["seq"], strict=True):
        if h != "-":
            bases[at] = other.upper() if human["strand"] == -1 else other.upper().translate(COMPLEMENT)
            at += human["strand"]
    return "".join(bases[GRCH38 - i] for i in range(3))


found = {s: codon(s) for s in ("pan_troglodytes", "gorilla_gorilla")}
assert set(found.values()) == {"CGA"}, found

(record,) = pysam.TabixFile(VCF).fetch(CHROM, HG19 - 1, HG19)
fields = record.split("\t")
call = dict(zip(fields[8].split(":"), fields[9].split(":"), strict=True))
reads = {base: sum(map(int, call[base].split(","))) for base in "ACGT"}
print(f"codons: {found}\nDenisova 3 at {CHROM}:{HG19} (hg19): reference {fields[3]}, genotype {call['GT']}, reads {reads}")
broken = reads["A"] == sum(reads.values()) > 0
print("Denisova 3 has the broken copy, like living humans" if broken else "Denisova 3 differs from living humans here")
