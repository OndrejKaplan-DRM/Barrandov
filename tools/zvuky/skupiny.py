"""Zvuky z volných nahrávek (CC0): co se hledá, jak má znít a kolik kusů je potřeba. Postup v docs/ZVUKY.md."""
import os

Z = os.environ.get("ZVUK", "/home/claude/zvuk").rstrip("/") + "/"
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")) + "/"
# skupina: (co má být v názvu – jeden z výrazů, části spojené + musí být všechny, @ = autor; čeho se vyvarovat; kusů; délka od–do [s]; smyčka; věta pro porovnání)
SKUPINY = {
    "stekot_maly": (["little dog barking", "@14fpanskabar+dog+yelp", "small dog+bark", "terrier+bark", "chihuahua", "puppy+bark", "dachshund", "@panska+dog+bark", "stekani", "dog+yap"], "", 7, (.12, 1.4), 0, "a small dog barking outdoors"),
    "stekot_velky": (["@panska+dog+bark", "stekani", "big dog+bark", "large dog+bark", "german shepherd", "labrador", "rottweiler", "dog+bark"], "", 7, (.12, 1.6), 0, "a large dog barking with a deep voice outdoors"),
    "pes_dech": (["@panska+dog+breath", "@panska+dog+sniff", "dog+pant", "dog+sniff", "dog+breath"], "", 3, (.8, 3.5), 0, "a dog panting and sniffing"),
    "znamka": (["dogcollar", "dog+collar", "dogleash", "dog+leash", "leash"], "", 4, (.25, 1.6), 0, "a metal dog tag jingling on a collar"),
    "deti": (["13-2 tram, street, kids", "playground", "children+play", "kids+play", "children+outside", "schoolyard"], "indoor", 3, (12, 18), 1, "children playing and shouting on an outdoor playground in the distance"),
    "hovor": (["@panska+people", "@panska+crowd", "walla", "people+talk", "crowd+talk", "murmur"], "phone radio tv", 3, (10, 16), 1, "a few people quietly talking outdoors, unintelligible murmur"),
    "smich": (["laugh+group", "people+laugh", "woman+laugh", "man+laugh", "girl+laugh"], "evil witch", 3, (.5, 2.2), 0, "a person laughing naturally"),
    "kocarek": (["stroller", "suitcase+wheel", "suitcases on wheels", "trolley medium", "trolley small", "shopping cart", "cart+pavement", "luggage"], "", 3, (5, 10), 1, "small wheels of a stroller rolling on a pavement"),
    "krok_beton": (["walking concrete", "@panska+walking+outsid", "@panska+chuze", "footstep+concrete", "footstep+asphalt", "footstep+pavement", "footsteps+sidewalk", "step+concrete"], "run", 10, (.12, .45), 0, "a single footstep of a shoe on concrete"),
    "krok_podpatek": (["heel+footstep", "high heel", "heels+walk"], "run", 6, (.08, .35), 0, "a single high heel footstep on pavement"),
    "krok_sterk": (["@panska+gravel", "footstep+gravel", "step+gravel", "walk+gravel"], "run", 7, (.15, .5), 0, "a single footstep on gravel"),
    "krok_trava": (["@panska+walking+leaves", "@panska+walking+grass", "chuze po listi", "footstep+grass", "walk+grass", "footstep+leaves", "walk+leaves"], "run", 7, (.15, .55), 0, "a single footstep in grass and dry leaves"),
    "krok_snih": (["@panska+snow", "chuze po snehu", "footstep+snow", "walk+snow", "step+snow"], "run", 7, (.18, .6), 0, "a single footstep in crunchy snow"),
    "krok_drevo": (["@panska+wooden", "footstep+wood", "step+wooden"], "run", 5, (.12, .45), 0, "a single footstep on a wooden floor"),
    "kos": (["turdus merula", "blackbird"], "beatles", 5, (1.2, 5), 0, "a blackbird singing its melodic song in the morning"),
    "sykora": (["great tit", "parus major", "blue tit"], "", 5, (.8, 3.5), 0, "a great tit singing two repeated notes"),
    "vrabci": (["sparrow", "passer domesticus"], "jack", 4, (.8, 4), 0, "house sparrows chirping"),
    "rorys": (["swift+scream", "swifts", "apus apus"], "taylor", 3, (.8, 4), 0, "swifts screaming high in the sky"),
    "penkava": (["chaffinch", "fringilla", "robin+song", "erithacus", "greenfinch"], "hood", 4, (1.2, 4), 0, "a small songbird singing in a tree"),
    "holub": (["pigeon+coo", "dove+coo", "wood pigeon", "collared dove", "pigeon"], "", 3, (1.2, 4), 0, "a pigeon cooing"),
    "vrana": (["crow+caw", "raven", "rook", "magpie", "jackdaw", "crows"], "", 5, (.4, 2.5), 0, "a crow cawing in the distance"),
    "cvrcci": (["crickets+night", "cricket+night", "crickets"], "frog", 2, (10, 16), 1, "crickets chirping on a summer night"),
    "tram_jede": (["@panska+tram passing", "@panska+tram leaving", "@panska+tram arrives", "@panska+tram in turn", "tramvaj", "@panska+tram, street", "tram pass", "tram+by", "streetcar pass"], "bell interior", 4, (7, 14), 0, "a tram passing by on rails"),
    "tram_uvnitr": (["@panska+tram ambient", "@panska+tram, inside", "tramvajuvnitr", "@panska+getting on the tram", "tram+inside", "tram+interior", "tram+ride", "streetcar+interior"], "", 3, (12, 18), 1, "interior of a moving electric tram, humming motor and rolling wheels"),
    "tram_zvonek": (["@panska+tram bell", "@panska+ringing tram", "@panska+be aware tram", "tram+bell", "tram+ring"], "", 4, (.4, 2.2), 0, "a tram warning bell ringing"),
    "tram_dvere": (["@16hpanskawil+door", "@panska+tram+door", "tram+door", "bus door", "bus+doors"], "", 4, (.8, 3.5), 0, "pneumatic doors of a tram or bus opening and closing"),
    "auto_jede": (["@panska+car, street", "@panska+car+pass", "car passing", "car pass by", "car passes", "cars+passing"], "race horn", 5, (3, 7), 0, "a single car passing by on a street"),
    "auto_mokro": (["car+wet", "car+rain+pass", "cars+rain"], "inside", 3, (3, 7), 0, "a car passing by on a wet road"),
    "autobus": (["@panska+bus ", "bus leav", "bus arriv", "bus depart", "bus+passing", "bus stop"], "", 2, (5, 11), 0, "a city bus pulling away from a bus stop"),
    "listi": (["wind+trees", "wind+leaves", "leaves+rustl", "trees+rustl"], "", 2, (14, 20), 1, "wind rustling through the leaves of trees"),
    "dest": (["@panska+rain", "rain on street", "rain+pavement", "rain+city", "rain+leaves", "light rain"], "thunder", 3, (12, 18), 1, "steady rain falling on a street"),
    "dest_strecha": (["rain+umbrella", "rain+car", "rain+roof"], "thunder", 2, (10, 16), 1, "rain drumming on an umbrella or a roof"),
    "hrom": (["thunder"], "rain", 5, (4, 11), 0, "a rolling thunder clap in the distance"),
    "ruch_den": (["housing estate", "@panska+garden", "@panska+park", "residential+quiet", "residential+ambien", "suburb", "neighborhood", "neighbourhood", "courtyard"], "night", 3, (16, 22), 1, "quiet residential neighbourhood ambience with distant traffic and birds"),
    "ruch_noc": (["@panska+night", "city+night", "night+suburb", "residential+night", "night+street"], "cricket club", 2, (16, 22), 1, "quiet city at night, distant traffic hum"),
    "sekacka": (["lawn mower", "lawnmower", "brush cutter", "grass trimmer"], "start", 2, (10, 16), 1, "a lawn mower running in the distance"),
    "potok": (["stream", "creek", "brook"], "data", 2, (10, 15), 1, "a small stream of water flowing over stones"),
    "mic": (["basketball+bounc", "ball+bounc", "football+kick", "soccer+kick"], "", 6, (.12, .7), 0, "a basketball bouncing on an outdoor court"),
    "tram_oblouk": (["@panska+tram in turn"], "", 1, (8, 14), 0, "tram wheels squealing in a curve"),
    "tram_odjezd": (["@panska+tram leaving"], "", 1, (8, 14), 0, "a tram departing from a stop with rising motor sound"),
    "sirena": (["air raid siren (prague)", "air raid siren", "siren test"], "game", 1, (20, 40), 0, "a rising and falling civil defence siren in a city"),
    "zvon": (["church bell", "@panska+zvon", "church+bells"], "synth", 2, (8, 20), 0, "church bells ringing in the distance"),
    "destnik": (["@panska+umbrella", "umbrella+open"], "", 2, (.3, 1.2), 0, "an umbrella being opened"),
    "voda_dest": (["water drops", "gutter", "drain+water", "dripping"], "cave", 2, (8, 14), 1, "water dripping from a roof gutter after rain"),
}
# výběr po prohlédnutí spektrogramů: síť dala přednost nahrávkám, kde volání holuba zaniká v šumu nebo do hřiště zní klakson
RUCNE = {
    "holub": [607243, 607224, 479589],                        # hrdlička zahradní, holub hřivnáč, holub věžák
    "deti": [479842],
    "tram_jede": [497560, 501426, 110379, 110380],              # čistý průjezd s vrcholem uprostřed; první je z Prahy
    "tram_oblouk": [497563],
    "tram_odjezd": [497564],
    "tram_uvnitr": [(422126, 10.0)],                             # Praha, od 10. vteřiny: rozjezd skončil, bez hlasu (rec.py)
}
# vyřazené: nahrávka je dobrá, ale do skupiny nepatří (malý pes mezi velkými)
VEN = {"stekot_velky": {420196}}
ZAKAZ = ("music, melody or a song", "electronic synthesizer sound effect", "wind noise hitting a microphone", "white noise and hiss", "a radio or television", "clicks and handling noise of a recorder")
