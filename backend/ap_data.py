"""Multilingual agricultural reference data (EN / TE / HI): AP districts, crops, and prevention tips."""

AP_DISTRICTS = [
    {"id": "guntur", "name_te": "గుంటూరు", "name_hi": "गुंटूर", "name_en": "Guntur", "lat": 16.3067, "lon": 80.4365, "crops": ["chilli", "cotton", "paddy"]},
    {"id": "krishna", "name_te": "కృష్ణా (మచిలీపట్నం)", "name_hi": "कृष्णा (मछलीपट्टनम)", "name_en": "Krishna", "lat": 16.1875, "lon": 81.1389, "crops": ["paddy", "blackgram", "sugarcane"]},
    {"id": "ntr", "name_te": "ఎన్టీఆర్ (విజయవాడ)", "name_hi": "एनटीआर (विजयवाड़ा)", "name_en": "NTR (Vijayawada)", "lat": 16.5062, "lon": 80.6480, "crops": ["paddy", "mango", "cotton"]},
    {"id": "west_godavari", "name_te": "పశ్చిమ గోదావరి", "name_hi": "पश्चिम गोदावरी", "name_en": "West Godavari", "lat": 16.5449, "lon": 81.5212, "crops": ["paddy", "banana", "coconut"]},
    {"id": "east_godavari", "name_te": "తూర్పు గోదావరి", "name_hi": "पूर्वी गोदावरी", "name_en": "East Godavari", "lat": 17.0005, "lon": 81.8040, "crops": ["paddy", "banana", "maize"]},
    {"id": "kakinada", "name_te": "కాకినాడ", "name_hi": "काकीनाडा", "name_en": "Kakinada", "lat": 16.9891, "lon": 82.2475, "crops": ["paddy", "banana", "cotton"]},
    {"id": "eluru", "name_te": "ఏలూరు", "name_hi": "एलुरु", "name_en": "Eluru", "lat": 16.7107, "lon": 81.0952, "crops": ["paddy", "maize", "palm_oil"]},
    {"id": "prakasam", "name_te": "ప్రకాశం (ఒంగోలు)", "name_hi": "प्रकाशम (ओंगोल)", "name_en": "Prakasam", "lat": 15.5057, "lon": 80.0499, "crops": ["chilli", "cotton", "blackgram"]},
    {"id": "palnadu", "name_te": "పల్నాడు", "name_hi": "पलनाडु", "name_en": "Palnadu", "lat": 16.2359, "lon": 80.0490, "crops": ["chilli", "cotton", "paddy"]},
    {"id": "bapatla", "name_te": "బాపట్ల", "name_hi": "बापटला", "name_en": "Bapatla", "lat": 15.9044, "lon": 80.4675, "crops": ["paddy", "blackgram", "chilli"]},
    {"id": "nellore", "name_te": "నెల్లూరు", "name_hi": "नेल्लोर", "name_en": "Nellore", "lat": 14.4426, "lon": 79.9865, "crops": ["paddy", "lemon", "blackgram"]},
    {"id": "tirupati", "name_te": "తిరుపతి", "name_hi": "तिरुपति", "name_en": "Tirupati", "lat": 13.6288, "lon": 79.4192, "crops": ["paddy", "groundnut", "mango"]},
    {"id": "chittoor", "name_te": "చిత్తూరు", "name_hi": "चित्तूर", "name_en": "Chittoor", "lat": 13.2172, "lon": 79.1003, "crops": ["tomato", "mango", "groundnut"]},
    {"id": "kadapa", "name_te": "వైఎస్ఆర్ కడప", "name_hi": "वाईएसआर कडपा", "name_en": "YSR Kadapa", "lat": 14.4673, "lon": 78.8242, "crops": ["banana", "groundnut", "cotton"]},
    {"id": "annamayya", "name_te": "అన్నమయ్య (రాయచోటి)", "name_hi": "अन्नमैया (रायचोटी)", "name_en": "Annamayya", "lat": 14.0545, "lon": 78.7519, "crops": ["tomato", "groundnut", "mango"]},
    {"id": "ananthapur", "name_te": "అనంతపురం", "name_hi": "अनंतपुरम", "name_en": "Ananthapuramu", "lat": 14.6819, "lon": 77.6006, "crops": ["groundnut", "cotton", "maize"]},
    {"id": "sri_sathya_sai", "name_te": "శ్రీ సత్యసాయి", "name_hi": "श्री सत्य साईं", "name_en": "Sri Sathya Sai", "lat": 14.1670, "lon": 77.8100, "crops": ["groundnut", "tomato", "maize"]},
    {"id": "kurnool", "name_te": "కర్నూలు", "name_hi": "कुरनूल", "name_en": "Kurnool", "lat": 15.8281, "lon": 78.0373, "crops": ["cotton", "chilli", "groundnut"]},
    {"id": "nandyal", "name_te": "నంద్యాల", "name_hi": "नंद्याल", "name_en": "Nandyal", "lat": 15.4777, "lon": 78.4836, "crops": ["paddy", "cotton", "chilli"]},
    {"id": "visakhapatnam", "name_te": "విశాఖపట్నం", "name_hi": "विशाखापत्तनम", "name_en": "Visakhapatnam", "lat": 17.6868, "lon": 83.2185, "crops": ["paddy", "mango", "banana"]},
    {"id": "anakapalli", "name_te": "అనకాపల్లి", "name_hi": "अनकापल्ली", "name_en": "Anakapalli", "lat": 17.6913, "lon": 83.0039, "crops": ["paddy", "sugarcane", "maize"]},
    {"id": "vizianagaram", "name_te": "విజయనగరం", "name_hi": "विजयनगरम", "name_en": "Vizianagaram", "lat": 18.1067, "lon": 83.3956, "crops": ["paddy", "maize", "mango"]},
    {"id": "srikakulam", "name_te": "శ్రీకాకుళం", "name_hi": "श्रीकाकुलम", "name_en": "Srikakulam", "lat": 18.2949, "lon": 83.8938, "crops": ["paddy", "groundnut", "blackgram"]},
    {"id": "konaseema", "name_te": "డా. బి.ఆర్. అంబేద్కర్ కోనసీమ", "name_hi": "कोनसीमा", "name_en": "Konaseema", "lat": 16.5787, "lon": 82.0061, "crops": ["paddy", "coconut", "banana"]},
]

CROPS = {
    "paddy": {
        "name_en": "Paddy (Rice)",
        "name_te": "వరి",
        "name_hi": "धान (चावल)",
        "variants": ["వరి", "వరిపంట", "వరిపైరు", "వరిలో", "paddy", "rice", "vari", "wari", "dhanyam", "धान", "चावल", "dhan", "dhaan"],
    },
    "chilli": {
        "name_en": "Chilli",
        "name_te": "మిరప",
        "name_hi": "मिर्च",
        "variants": ["మిరప", "మిర్చి", "మిరపకాయ", "chilli", "chili", "mirchi", "mirapa", "मिर्च", "मिर्ची", "mirch"],
    },
    "cotton": {
        "name_en": "Cotton",
        "name_te": "పత్తి",
        "name_hi": "कपास",
        "variants": ["పత్తి", "పత్తిలో", "cotton", "patti", "pathi", "kapas", "कपास"],
    },
    "tomato": {
        "name_en": "Tomato",
        "name_te": "టమోటా",
        "name_hi": "टमाटर",
        "variants": ["టమోటా", "టమాటా", "టమాటో", "tomato", "tamata", "tamota", "टमाटर", "tamatar"],
    },
    "groundnut": {
        "name_en": "Groundnut",
        "name_te": "వేరుశనగ",
        "name_hi": "मूंगफली",
        "variants": ["వేరుశనగ", "వేరుసెనగ", "పల్లీలు", "groundnut", "peanut", "verusanaga", "palli", "मूंगफली", "moongfali"],
    },
    "maize": {
        "name_en": "Maize (Corn)",
        "name_te": "మొక్కజొన్న",
        "name_hi": "मक्का",
        "variants": ["మొక్కజొన్న", "మక్కజొన్న", "జొన్న", "maize", "corn", "mokkajonna", "मक्का", "makka"],
    },
    "mango": {
        "name_en": "Mango",
        "name_te": "మామిడి",
        "name_hi": "आम",
        "variants": ["మామిడి", "మావిడి", "mango", "mamidi", "आम", "aam"],
    },
    "banana": {
        "name_en": "Banana",
        "name_te": "అరటి",
        "name_hi": "केला",
        "variants": ["అరటి", "అరిటి", "banana", "arati", "plantain", "केला", "kela"],
    },
    "blackgram": {
        "name_en": "Blackgram",
        "name_te": "మినుము",
        "name_hi": "उड़द",
        "variants": ["మినుము", "మినుములు", "మినప", "blackgram", "minumu", "urad", "उड़द"],
    },
    "brinjal": {
        "name_en": "Brinjal (Eggplant)",
        "name_te": "వంకాయ",
        "name_hi": "बैंगन",
        "variants": ["వంకాయ", "వంగ", "brinjal", "eggplant", "vankaya", "बैंगन", "baingan"],
    },
    "wheat": {
        "name_en": "Wheat",
        "name_te": "గోధుమ",
        "name_hi": "गेहूं",
        "variants": ["గోధుమ", "wheat", "godhuma", "गेहूं", "gehun", "gehu"],
    },
    "sugarcane": {
        "name_en": "Sugarcane",
        "name_te": "చెరుకు",
        "name_hi": "गन्ना",
        "variants": ["చెరుకు", "sugarcane", "cheruku", "गन्ना", "ganna"],
    },
}

PLANT_PARTS = [
    {"id": "leaf", "en": "Leaves", "te": "ఆకులు", "hi": "पत्ते", "keywords": ["ఆకు", "ఆకులు", "ఆకుల", "leaf", "leaves", "aaku", "aku", "patte", "patta", "पत्ते", "पत्ता", "पत्ती", "पत्तियां", "पत्तों"]},
    {"id": "stem", "en": "Stem", "te": "కాండం", "hi": "तना", "keywords": ["కాండం", "కొమ్మ", "stem", "branch", "kaandam", "tana", "तना", "डंठल"]},
    {"id": "fruit", "en": "Fruit / Pod", "te": "కాయ / పండు", "hi": "फल / फली", "keywords": ["కాయ", "పండు", "మిరపకాయ", "fruit", "pod", "kaya", "pandu", "fal", "फल", "फली"]},
    {"id": "root", "en": "Roots", "te": "వేర్లు", "hi": "जड़ें", "keywords": ["వేరు", "వేర్లు", "root", "roots", "verlu", "jad", "जड़", "जड़ें"]},
    {"id": "whole", "en": "Whole plant", "te": "మొత్తం మొక్క", "hi": "पूरा पौधा", "keywords": ["మొత్తం మొక్క", "మొక్క అంతా", "whole plant", "plant", "paudha", "पूरा पौधा", "पौधा"]},
]

PREVENTION_TIPS = [
    {
        "id": "tip1",
        "category": "seed",
        "title_en": "Seed Treatment",
        "title_te": "విత్తన శుద్ధి",
        "title_hi": "बीज उपचार",
        "body_en": "Following recommended seed treatment before sowing reduces early seed- and soil-borne diseases.",
        "body_te": "విత్తే ముందు సిఫార్సు చేసిన విత్తన శుద్ధి పాటిస్తే తొలి దశ తెగుళ్ళు తగ్గుతాయి.",
        "body_hi": "बुवाई से पहले अनुशंसित बीज उपचार करने से शुरुआती बीज और मिट्टी जनित रोग कम होते हैं।",
    },
    {
        "id": "tip2",
        "category": "nutrition",
        "title_en": "Balanced Nutrition",
        "title_te": "సమతుల్య ఎరువుల వాడకం",
        "title_hi": "संतुलित पोषण",
        "body_en": "Apply balanced nutrients based on soil testing; excessive nitrogen increases susceptibility to pests and fungal disease.",
        "body_te": "మట్టి పరీక్ష ఆధారంగా సమతుల్య ఎరువులు వేయండి. అధిక నత్రజని వల్ల తెగుళ్ళు, పురుగులు పెరిగే అవకాశం ఉంటుంది.",
        "body_hi": "मिट्टी जांच के आधार पर संतुलित उर्वरक डालें। अधिक नाइट्रोजन से कीट और फफूंद रोग बढ़ सकते हैं।",
    },
    {
        "id": "tip3",
        "category": "scouting",
        "title_en": "Regular Field Scouting",
        "title_te": "క్రమం తప్పకుండా పొలం పరిశీలన",
        "title_hi": "नियमित खेत निरीक्षण",
        "body_en": "Inspect upper and lower leaf surfaces across the field weekly to catch diseases and pests early.",
        "body_te": "పొలం నాలుగు మూలల్లో ఆకుల పైభాగం మరియు క్రింది భాగాన్ని పరిశీలించి సమస్యలను తొలి దశలోనే గుర్తించండి.",
        "body_hi": "समस्याओं को शुरुआती अवस्था में पकड़ने के लिए सप्ताह में एक बार पत्तियों के ऊपर और नीचे दोनों तरफ जांच करें।",
    },
    {
        "id": "tip4",
        "category": "water",
        "title_en": "Proper Drainage",
        "title_te": "సరైన నీటి పారుదల",
        "title_hi": "उचित जल निकासी",
        "body_en": "Keep drainage channels clear after heavy rain to prevent standing water and root stress.",
        "body_te": "భారీ వర్షాల తర్వాత పొలంలో నీరు నిల్వ ఉండకుండా డ్రైనేజీ కాలువలు శుభ్రంగా ఉంచండి.",
        "body_hi": "भारी बारिश के बाद जलभराव और जड़ों के सड़ने से बचने के लिए नालियां साफ रखें।",
    },
    {
        "id": "tip5",
        "category": "safety",
        "title_en": "Safe Label Compliance",
        "title_te": "సురక్షిత మందుల వాడకం",
        "title_hi": "सुरक्षित दवा उपयोग",
        "body_en": "Always follow CIB&RC product labels and consult your local Agricultural Officer (RSK/KVK) before applying crop protection products.",
        "body_te": "ఏదైనా మందు వాడే ముందు CIB&RC లేబుల్ మరియు మీ సమీప వ్యవసాయ అధికారి (RSK/KVK) సూచన తప్పక పాటించండి.",
        "body_hi": "कोई भी दवा छिड़कने से पहले CIB&RC लेबल और स्थानीय कृषि अधिकारी (KVK/RSK) की सलाह अवश्य लें।",
    },
    {
        "id": "tip6",
        "category": "rotation",
        "title_en": "Crop Rotation",
        "title_te": "పంట మార్పిడి",
        "title_hi": "फसल चक्र",
        "body_en": "Rotating crops across seasons reduces build-up of soil-borne pathogens and recurring pests.",
        "body_te": "ప్రతి సీజన్‌లో ఒకే పంట వేయకుండా మార్పిడి చేయడం వల్ల నేలలో ఉండే తెగుళ్ళు తగ్గుతాయి.",
        "body_hi": "हर मौसम में फसल बदलकर लगाने से मिट्टी में मौजूद रोग और कीट कम होते हैं।",
    },
]


def find_district(district_id=None, lat=None, lon=None):
    if district_id:
        key = district_id.strip().lower()
        for d in AP_DISTRICTS:
            if (
                d["id"] == key
                or d["name_en"].lower() == key
                or d["name_te"] == district_id.strip()
                or d["name_hi"] == district_id.strip()
            ):
                return d
    if lat is not None and lon is not None:
        return min(
            AP_DISTRICTS,
            key=lambda d: (d["lat"] - lat) ** 2 + (d["lon"] - lon) ** 2,
        )
    return None


def get_crop_meta(crop_key_or_name):
    if not crop_key_or_name:
        return None
    low = crop_key_or_name.strip().lower()
    if low in CROPS:
        return {"id": low, **CROPS[low]}
    for cid, meta in CROPS.items():
        if meta["name_en"].lower() == low or meta["name_te"] == crop_key_or_name.strip() or meta["name_hi"] == crop_key_or_name.strip():
            return {"id": cid, **meta}
        if any(v.lower() == low for v in meta["variants"]):
            return {"id": cid, **meta}
    return None
