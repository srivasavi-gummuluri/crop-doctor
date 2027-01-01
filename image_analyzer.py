"""Full-image Pillow crop screening + A-J multilingual report builder (EN / TE / HI).

Scans the entire uploaded image across a 4x4 grid to measure healthy green,
yellow/chlorotic, brown/necrotic, dark/spot, and white/powdery ratios, locating
affected regions honestly. Never claims a confirmed diagnosis from a photo alone
and never invents pesticide dosages.
"""

import io
from typing import Any, Dict, List

from PIL import Image

from backend.ap_data import get_crop_meta
from backend.crop_intelligence import get_crop_stage_tip


DISEASE_PROFILES = {
    "brown_spots": {
        "name_en": "Possible Leaf Spot / Fungal Blight",
        "name_te": "ఆకు మచ్చ / అగ్గి తెగులు (అనుమానం)",
        "name_hi": "संभावित पत्ता दाग / फफूंद झुलसा",
        "severity": "moderate",
        "sections_en": {
            "A_disease_name": "Possible Leaf Spot or Fungal/Bacterial Blight (preliminary visual screening)",
            "B_symptoms": "Brown, tan, or dark necrotic patches visible on leaf surfaces.",
            "C_causes": "Often linked to fungal pathogens (leaf spot, blast, blight), high humidity, or leaf wetness.",
            "D_immediate_actions": "Isolate severely affected leaves if few; avoid overhead watering in the evening.",
            "E_cultural_treatment": "Maintain proper plant spacing for airflow and remove heavily fallen debris.",
            "F_biological_treatment": "Ask your local KVK/RSK officer about approved bio-fungicides (e.g., Trichoderma-based options).",
            "G_chemical_guidance": "Do not apply unverified sprays. Consult your Agricultural Officer for CIB&RC-approved fungicides suited to your exact crop.",
            "H_usage_instructions": "Always follow the manufacturer label rate, safety gear, and pre-harvest interval (PHI).",
            "I_precautions": "Wear gloves and mask when handling sprays; avoid spraying in rain or strong winds.",
            "J_future_prevention": "Use treated seed, practice crop rotation, and avoid excessive nitrogen fertilizer.",
        },
        "sections_te": {
            "A_disease_name": "ఆకు మచ్చ లేదా అగ్గి తెగులు (ప్రాథమిక ఫోటో పరిశీలన)",
            "B_symptoms": "ఆకులపై గోధుమ రంగు లేదా ముదురు మచ్చలు కనిపిస్తున్నాయి.",
            "C_causes": "ఫంగస్ లేదా బ్యాక్టీరియా తెగుళ్ళు, అధిక తేమ మరియు ఆకులపై నీరు ఎక్కువసేపు ఉండటం వల్ల కలగవచ్చు.",
            "D_immediate_actions": "కొన్ని ఆకులకే ఉంటే వాటిని తొలగించి నాశనం చేయండి; సాయంత్రం వేళల్లో ఆకులపై నీరు చల్లకండి.",
            "E_cultural_treatment": "గాలి ప్రసరణ కోసం మొక్కల మధ్య సరైన దూరం ఉంచి, రాలిన ఆకులను శుభ్రం చేయండి.",
            "F_biological_treatment": "అనుమోదిత జీవ నియంత్రణ (ఉదా: ట్రైకోడెర్మా) కోసం మీ RSK/KVK వ్యవసాయ అధికారిని అడగండి.",
            "G_chemical_guidance": "తెలియని మందులు వాడకండి. మీ పంటకు తగిన CIB&RC ఆమోదిత మందుల కోసం వ్యవసాయ అధికారిని సంప్రదించండి.",
            "H_usage_instructions": "ఎల్లప్పుడూ మందు లేబుల్‌పై ఉన్న మోతాదు మరియు భద్రతా సూచనలను మాత్రమే పాటించండి.",
            "I_precautions": "మందు పిచికారీ సమయంలో చేతి తొడుగులు, మాస్క్ ధరించండి; వర్షం లేదా గాలి ఎక్కువగా ఉన్నప్పుడు చేయకండి.",
            "J_future_prevention": "విత్తన శుద్ధి, పంట మార్పిడి పాటించండి మరియు యూరియాను అధికంగా వేయకండి.",
        },
        "sections_hi": {
            "A_disease_name": "संभावित पत्ता दाग या फफूंद/जीवाणु झुलसा (प्रारंभिक जांच)",
            "B_symptoms": "पत्तियों पर भूरे या गहरे रंग के दाग दिखाई दे रहे हैं।",
            "C_causes": "यह फफूंद/जीवाणु रोग, अधिक नमी या पत्तियों पर पानी जमा रहने के कारण हो सकता है।",
            "D_immediate_actions": "यदि कम पत्तियां प्रभावित हैं तो उन्हें अलग कर दें; शाम को पत्तियों पर पानी न डालें।",
            "E_cultural_treatment": "हवा आने-जाने के लिए उचित दूरी रखें और गिरी हुई सूखी पत्तियां हटा दें।",
            "F_biological_treatment": "स्वीकृत जैविक फफूंदनाशक (जैसे ट्राइकोडर्मा आधारित) के लिए स्थानीय KVK/कृषि अधिकारी से पूछें।",
            "G_chemical_guidance": "बिना पुष्टि के रसायन न छिड़कें। अपनी फसल के लिए CIB&RC स्वीकृत दवा हेतु कृषि अधिकारी से सलाह लें।",
            "H_usage_instructions": "हमेशा उत्पाद लेबल पर लिखी मात्रा, सुरक्षा नियम और कटाई-पूर्व अंतराल (PHI) का पालन करें।",
            "I_precautions": "छिड़काव के समय दस्ताने और मास्क पहनें; बारिश या तेज़ हवा में छिड़काव न करें।",
            "J_future_prevention": "बीज उपचार करें, फसल चक्र अपनाएं और अधिक नाइट्रोजन (यूरिया) से बचें।",
        },
        "friendly_en": ["Check whether spots are spreading to nearby plants.", "Avoid excess urea and evening leaf watering.", "Show this photo to your local Agricultural Officer before spraying."],
        "friendly_te": ["మచ్చలు పక్క మొక్కలకు వ్యాపిస్తున్నాయో గమనించండి.", "యూరియా ఎక్కువ వేయకండి మరియు సాయంత్రం ఆకులపై నీరు చల్లకండి.", "మందు వేసే ముందు ఈ ఫోటోను వ్యవసాయ అధికారికి చూపించండి."],
        "friendly_hi": ["देखें कि दाग पास के पौधों पर फैल रहे हैं या नहीं।", "अधिक यूरिया और शाम को पत्तों पर सिंचाई से बचें।", "दवा छिड़कने से पहले यह फोटो कृषि अधिकारी को दिखाएं।"],
    },
    "yellow_leaves": {
        "name_en": "Possible Yellowing / Nutrient or Water Stress",
        "name_te": "ఆకులు పసుపు రంగులోకి మారడం / పోషక లోపం",
        "name_hi": "संभावित पीलापन / पोषक तत्व या पानी का तनाव",
        "severity": "moderate",
        "sections_en": {
            "A_disease_name": "Possible Chlorosis / Nutrient Deficiency or Root Stress",
            "B_symptoms": "Yellowing or pale green areas across leaf blades.",
            "C_causes": "Commonly linked to nitrogen/iron/zinc deficiency, waterlogging, drought, or sap-sucking pests.",
            "D_immediate_actions": "Check soil moisture and inspect leaf undersides for tiny sucking insects.",
            "E_cultural_treatment": "Improve field drainage if soil is soggy, or irrigate gently if dry.",
            "F_biological_treatment": "Use well-decomposed farmyard manure / soil-test-based organic enrichment.",
            "G_chemical_guidance": "Avoid blind sprays. Get a soil test or confirm deficiency with your RSK/KVK officer.",
            "H_usage_instructions": "Follow soil-test recommendations and official product labels for any micronutrient correction.",
            "I_precautions": "Do not mix incompatible fertilizers and pesticides in the same tank.",
            "J_future_prevention": "Test soil regularly and maintain balanced NPK + micronutrients.",
        },
        "sections_te": {
            "A_disease_name": "క్లోరోసిస్ / పోషక లోపం లేదా నీటి ఒత్తిడి (అనుమానం)",
            "B_symptoms": "ఆకులు పసుపు రంగు లేదా లేత ఆకుపచ్చ రంగులోకి మారుతున్నాయి.",
            "C_causes": "నత్రజని/ఇనుము/జింక్ లోపం, నీరు నిల్వ ఉండటం, నీటి ఎద్దడి లేదా రసం పీల్చే పురుగుల వల్ల కావచ్చు.",
            "D_immediate_actions": "నేల తేమను సరిచూడండి మరియు ఆకుల అడుగు భాగంలో చిన్న పురుగులు ఉన్నాయో పరిశీలించండి.",
            "E_cultural_treatment": "నీరు నిల్వ ఉంటే డ్రైనేజీ సరిచేయండి; పొడిగా ఉంటే తేలికపాటి నీరు పెట్టండి.",
            "F_biological_treatment": "మట్టి పరీక్ష ఆధారంగా బాగా కుళ్ళిన పశువుల ఎరువు వాడండి.",
            "G_chemical_guidance": "గుడ్డిగా మందులు వేయకండి. RSK/KVK అధికారితో పోషక లోపాన్ని నిర్ధారించుకోండి.",
            "H_usage_instructions": "సూక్ష్మ పోషకాలు వాడే ముందు లేబుల్ మరియు మట్టి పరీక్ష సూచనలు పాటించండి.",
            "I_precautions": "ఒకే ట్యాంకులో తగని ఎరువులు మరియు పురుగుమందులు కలపకండి.",
            "J_future_prevention": "క్రమంగా మట్టి పరీక్ష చేయించి సమతుల్య ఎరువులు వేయండి.",
        },
        "sections_hi": {
            "A_disease_name": "संभावित क्लोरोसिस / पोषक तत्व की कमी या जल तनाव",
            "B_symptoms": "पत्तियों पर पीलापन या हल्का हरा रंग दिखाई दे रहा है।",
            "C_causes": "यह नाइट्रोजन/आयरन/जिंक की कमी, जलभराव, सूखा या रस चूसक कीटों के कारण हो सकता है।",
            "D_immediate_actions": "मिट्टी की नमी जांचें और पत्तों के नीचे छोटे रस चूसक कीटों की जांच करें।",
            "E_cultural_treatment": "जलभराव हो तो निकासी ठीक करें और मिट्टी सूखी हो तो हल्की सिंचाई दें।",
            "F_biological_treatment": "मिट्टी जांच के अनुसार अच्छी सड़ी हुई गोबर खाद/जैविक खाद का उपयोग करें।",
            "G_chemical_guidance": "बिना जांच के छिड़काव न करें। KVK/कृषि अधिकारी से कमी की पुष्टि कराएं।",
            "H_usage_instructions": "किसी भी सूक्ष्म पोषक तत्व का उपयोग लेबल और मिट्टी जांच सलाह के अनुसार करें।",
            "I_precautions": "एक ही टैंक में असंगत खाद और कीटनाशक न मिलाएं।",
            "J_future_prevention": "नियमित मिट्टी जांच कराएं और संतुलित NPK + सूक्ष्म पोषक तत्व दें।",
        },
        "friendly_en": ["Check whether young leaves or older leaves turned yellow first.", "Inspect soil moisture and leaf undersides.", "Consider a soil test before adding extra fertilizer."],
        "friendly_te": ["చిన్న ఆకులు ముందుగా పసుపు అయ్యాయా లేక పెద్ద ఆకులా గమనించండి.", "నేల తేమ మరియు ఆకుల అడుగు భాగాన్ని పరిశీలించండి.", "అదనపు ఎరువు వేసే ముందు మట్టి పరీక్ష చేయించండి."],
        "friendly_hi": ["देखें कि पहले नए पत्ते पीले हुए या पुराने पत्ते।", "मिट्टी की नमी और पत्तों के निचले हिस्से की जांच करें।", "अतिरिक्त खाद डालने से पहले मिट्टी जांच कराएं।"],
    },
    "white_patches": {
        "name_en": "Possible White Powdery / Fungal Coating",
        "name_te": "తెల్లని పొడి / బూడిద తెగులు (అనుమానం)",
        "name_hi": "संभावित सफेद चूर्ण / फफूंद परत",
        "severity": "moderate",
        "sections_en": {
            "A_disease_name": "Possible Powdery Mildew / Whitefly or Mineral Deposit",
            "B_symptoms": "White patches or powdery coating visible on leaf surfaces.",
            "C_causes": "Often fungal powdery mildew, whitefly/mealybug activity, or hard-water spray residue.",
            "D_immediate_actions": "Rub a tiny patch gently and inspect undersides for tiny white insects.",
            "E_cultural_treatment": "Improve sunlight and airflow by pruning crowded leaves.",
            "F_biological_treatment": "Consult KVK/RSK for approved sulfur-free or neem-based eco options where suitable.",
            "G_chemical_guidance": "Confirm whether it is fungus or insect before choosing any CIB&RC-approved product.",
            "H_usage_instructions": "Follow exact label guidelines and avoid spraying during peak midday heat.",
            "I_precautions": "Wear protective mask and wash hands thoroughly after handling.",
            "J_future_prevention": "Ensure proper row spacing and avoid overly damp, shaded canopies.",
        },
        "sections_te": {
            "A_disease_name": "బూడిద తెగులు / తెల్ల దోమ లేదా ఖనిజ మచ్చలు (అనుమానం)",
            "B_symptoms": "ఆకులపై తెల్లని మచ్చలు లేదా పొడి లాంటి పూత కనిపిస్తోంది.",
            "C_causes": "బూడిద తెగులు (ఫంగస్), తెల్ల దోమ/పిండి నల్లి లేదా ఉప్పు నీటి స్ప్రే వల్ల కావచ్చు.",
            "D_immediate_actions": "ఒక ఆకుపై మెల్లగా తాకి పరిశీలించండి మరియు ఆకుల అడుగున తెల్ల పురుగులు ఉన్నాయో చూడండి.",
            "E_cultural_treatment": "గాలి మరియు ఎండ తగిలేలా దట్టమైన ఆకులను తగ్గించండి.",
            "F_biological_treatment": "అనువైన వేప ఆధారిత లేదా జీవ నియంత్రణ మార్గాల కోసం RSK/KVK ను సంప్రదించండి.",
            "G_chemical_guidance": "ఇది ఫంగస్‌నా లేక పురుగునా అని నిర్ధారించుకున్న తర్వాతే CIB&RC ఆమోదిత మందు ఎంచుకోండి.",
            "H_usage_instructions": "మధ్యాహ్నం తీవ్ర ఎండలో పిచికారీ చేయకండి; లేబుల్ సూచనలు పాటించండి.",
            "I_precautions": "మాస్క్ ధరించి, పని పూర్తయ్యాక చేతులు బాగా కడుక్కోండి.",
            "J_future_prevention": "మొక్కల మధ్య సరైన దూరం ఉంచి నీడ/తేమ ఎక్కువగా లేకుండా చూడండి.",
        },
        "sections_hi": {
            "A_disease_name": "संभावित चूर्णी फफूंदी (पाउडरी मिल्ड्यू) / सफेद मक्खी या खनिज जमाव",
            "B_symptoms": "पत्तियों पर सफेद दाग या पाउडर जैसी परत दिखाई दे रही है।",
            "C_causes": "यह पाउडरी मिल्ड्यू फफूंद, सफेद मक्खी/मिलीबग या खारे पानी के जमाव के कारण हो सकता है।",
            "D_immediate_actions": "हल्के से छूकर देखें और पत्तों के नीचे सफेद कीटों की जांच करें।",
            "E_cultural_treatment": "धूप और हवा बढ़ाने के लिए घनी पत्तियों की छंटाई करें।",
            "F_biological_treatment": "उपयुक्त नीम-आधारित या जैविक विकल्पों के लिए KVK/कृषि अधिकारी से सलाह लें।",
            "G_chemical_guidance": "फफूंद या कीट की पहचान के बाद ही CIB&RC स्वीकृत दवा चुनें।",
            "H_usage_instructions": "दोपहर की तेज़ धूप में छिड़काव न करें; लेबल निर्देशों का पालन करें।",
            "I_precautions": "मास्क पहनें और काम के बाद हाथ अच्छी तरह धोएं।",
            "J_future_prevention": "पौधों के बीच उचित दूरी रखें ताकि नमी व छाया अधिक न रहे।",
        },
        "friendly_en": ["Check leaf undersides to rule out whitefly or mealybugs.", "Improve airflow around crowded leaves.", "Get expert confirmation before spraying."],
        "friendly_te": ["ఆకుల అడుగున తెల్ల దోమ లేదా పిండి నల్లి ఉన్నాయో చూడండి.", "మొక్కల మధ్య గాలి తగిలేలా చూడండి.", "స్ప్రే చేసే ముందు నిపుణుల నిర్ధారణ తీసుకోండి."],
        "friendly_hi": ["पत्तों के नीचे सफेद मक्खी या मिलीबग की जांच करें।", "घनी पत्तियों के आसपास हवा का प्रवाह बढ़ाएं।", "छिड़काव से पहले विशेषज्ञ से पुष्टि कराएं।"],
    },
    "healthy": {
        "name_en": "Predominantly Healthy Foliage",
        "name_te": "ఎక్కువగా ఆరోగ్యంగా ఉన్న ఆకులు",
        "name_hi": "मुख्यतः स्वस्थ पत्तियां",
        "severity": "low",
        "sections_en": {
            "A_disease_name": "Mostly healthy green foliage detected (preliminary scan)",
            "B_symptoms": "Strong green coloration with minimal discolored areas in the photo.",
            "C_causes": "No major visible lesion cluster detected in full-image scan.",
            "D_immediate_actions": "Continue regular weekly scouting of both upper and lower leaf surfaces.",
            "E_cultural_treatment": "Maintain balanced irrigation and clean field bunds.",
            "F_biological_treatment": "Keep beneficial insects safe by avoiding unnecessary chemical sprays.",
            "G_chemical_guidance": "No treatment advised from this image alone.",
            "H_usage_instructions": "Re-check with a close-up photo if new spots or curling appear.",
            "I_precautions": "Never spray preventively with harsh chemicals without a verified need.",
            "J_future_prevention": "Follow crop rotation, balanced nutrition, and weather alerts.",
        },
        "sections_te": {
            "A_disease_name": "ఆకులు ఎక్కువగా ఆరోగ్యంగా కనిపిస్తున్నాయి (ప్రాథమిక పరిశీలన)",
            "B_symptoms": "ఫోటోలో ఆకుపచ్చ రంగు బాగా ఉంది, పెద్ద మచ్చలు కనిపించడం లేదు.",
            "C_causes": "ఈ ఫోటోలో తీవ్రమైన తెగులు గుర్తులు కనిపించలేదు.",
            "D_immediate_actions": "వారానికోసారి ఆకుల పైభాగం మరియు క్రింది భాగాన్ని సాధారణంగా పరిశీలించండి.",
            "E_cultural_treatment": "సమతుల్య నీటి పారుదల మరియు శుభ్రమైన పొలం గట్లు పాటించండి.",
            "F_biological_treatment": "అవసరం లేని రసాయన స్ప్రేలు నివారించి మిత్ర పురుగులను కాపాడండి.",
            "G_chemical_guidance": "ఈ ఫోటో ఆధారంగా ఎటువంటి మందు అవసరం లేదు.",
            "H_usage_instructions": "కొత్త మచ్చలు లేదా ముడత కనిపిస్తే దగ్గరి నుండి ఫోటో తీసి మళ్ళీ పరీక్షించండి.",
            "I_precautions": "అవసరం లేకుండా బలమైన రసాయనాలు పిచికారీ చేయకండి.",
            "J_future_prevention": "పంట మార్పిడి, సమతుల్య పోషకాలు మరియు వాతావరణ సూచనలు పాటించండి.",
        },
        "sections_hi": {
            "A_disease_name": "पत्तियां मुख्यतः स्वस्थ दिखाई दे रही हैं (प्रारंभिक जांच)",
            "B_symptoms": "फोटो में हरा रंग अच्छा है और बड़े खराब हिस्से कम दिख रहे हैं।",
            "C_causes": "इस पूरी छवि जांच में कोई बड़ा रोग धब्बा नहीं दिखा।",
            "D_immediate_actions": "सप्ताह में एक बार पत्तियों के ऊपर और नीचे नियमित जांच जारी रखें।",
            "E_cultural_treatment": "संतुलित सिंचाई और साफ मेड़ बनाए रखें।",
            "F_biological_treatment": "अनावश्यक रासायनिक छिड़काव न करके मित्र कीटों को सुरक्षित रखें।",
            "G_chemical_guidance": "इस फोटो के आधार पर किसी दवा की सलाह नहीं है।",
            "H_usage_instructions": "यदि नए दाग या पत्ते मुड़ना दिखे तो नज़दीकी फोटो लेकर फिर जांचें।",
            "I_precautions": "बिना आवश्यकता के तेज़ रसायनों का छिड़काव न करें।",
            "J_future_prevention": "फसल चक्र, संतुलित पोषण और मौसम अलर्ट का पालन करें।",
        },
        "friendly_en": ["Your leaf photo looks mostly green and healthy.", "Keep scouting weekly, especially after rain.", "Avoid unnecessary pesticide sprays."],
        "friendly_te": ["మీ ఆకు ఫోటో ఎక్కువగా ఆరోగ్యంగా కనిపిస్తోంది.", "ముఖ్యంగా వర్షం తర్వాత వారానికోసారి పరిశీలించండి.", "అవసరం లేని మందులు పిచికారీ చేయకండి."],
        "friendly_hi": ["आपकी पत्ती की फोटो मुख्यतः स्वस्थ दिखाई दे रही है।", "विशेषकर बारिश के बाद सप्ताह में एक बार जांच करें।", "अनावश्यक कीटनाशक छिड़काव से बचें।"],
    },
}


def _classify_pixel(r: int, g: int, b: int) -> str:
    """Fast RGB heuristic for plant foliage pixel classification."""
    total = r + g + b
    if total < 45:
        return "dark_spot"
    if r > 205 and g > 205 and b > 205 and max(r, g, b) - min(r, g, b) < 28:
        return "white_patch"
    if g > r + 15 and g > b + 15 and g > 55:
        return "healthy_green"
    if r > 130 and g > 115 and b < min(r, g) - 35 and abs(r - g) < 55:
        return "yellow"
    if r > g and r > b and r > 70 and g >= 35 and b < g:
        return "brown"
    if total > 60 and g > b and r > b:
        return "yellow"
    return "background"


def analyze_image_bytes(
    image_bytes: bytes,
    crop_hint: str = "",
    crop_age: str = "",
    plant_part: str = "",
    symptoms: str = "",
    language: str = "en",
) -> Dict[str, Any]:
    """Perform a genuine full-frame Pillow pixel & 4x4 grid scan and return an A-J report."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    scan = img.copy()
    scan.thumbnail((240, 240))
    w, h = scan.size
    pixels = scan.load()

    counts = {
        "healthy_green": 0,
        "yellow": 0,
        "brown": 0,
        "dark_spot": 0,
        "white_patch": 0,
        "background": 0,
    }

    grid = 4
    cell_w = max(1, w // grid)
    cell_h = max(1, h // grid)
    regions: List[Dict[str, Any]] = []

    for gy in range(grid):
        for gx in range(grid):
            x0, y0 = gx * cell_w, gy * cell_h
            x1 = w if gx == grid - 1 else (gx + 1) * cell_w
            y1 = h if gy == grid - 1 else (gy + 1) * cell_h
            cell_issue = 0
            cell_total = 0
            cell_counts = {"yellow": 0, "brown": 0, "dark_spot": 0, "white_patch": 0}
            for y in range(y0, y1, 2):
                for x in range(x0, x1, 2):
                    r, g, b = pixels[x, y]
                    label = _classify_pixel(r, g, b)
                    counts[label] += 1
                    cell_total += 1
                    if label in cell_counts:
                        cell_counts[label] += 1
                        cell_issue += 1
            if cell_total > 0:
                issue_ratio = cell_issue / cell_total
                if issue_ratio >= 0.34:
                    dom = max(cell_counts, key=cell_counts.get)
                    regions.append({
                        "x": round(x0 / w * 100, 1),
                        "y": round(y0 / h * 100, 1),
                        "w": round((x1 - x0) / w * 100, 1),
                        "h": round((y1 - y0) / h * 100, 1),
                        "label": dom,
                        "ratio": round(issue_ratio * 100, 1),
                    })

    plant_pixels = max(
        1,
        counts["healthy_green"] + counts["yellow"] + counts["brown"] + counts["dark_spot"] + counts["white_patch"],
    )
    ratios = {
        "healthy_green_pct": round(counts["healthy_green"] / plant_pixels * 100, 1),
        "yellow_pct": round(counts["yellow"] / plant_pixels * 100, 1),
        "brown_pct": round(counts["brown"] / plant_pixels * 100, 1),
        "dark_spot_pct": round(counts["dark_spot"] / plant_pixels * 100, 1),
        "white_patch_pct": round(counts["white_patch"] / plant_pixels * 100, 1),
    }

    # Combine visual ratios + farmer symptom hint honestly
    sym_low = (symptoms or "").lower()
    if any(k in sym_low for k in ["white", "తెల్ల", "సఫే", "सफेद", "tellani", "safed", "powder"]):
        key = "white_patches"
    elif any(k in sym_low for k in ["yellow", "పసుపు", "पील", "pasupu", "peele"]):
        key = "yellow_leaves"
    elif any(k in sym_low for k in ["spot", "brown", "మచ్చ", "దాగ", "दाग", "machalu", "daag"]):
        key = "brown_spots"
    else:
        brown_score = ratios["brown_pct"] + ratios["dark_spot_pct"]
        if ratios["white_patch_pct"] >= 22:
            key = "white_patches"
        elif brown_score >= 22 and brown_score >= ratios["yellow_pct"]:
            key = "brown_spots"
        elif ratios["yellow_pct"] >= 25:
            key = "yellow_leaves"
        else:
            key = "healthy"

    profile = DISEASE_PROFILES[key]
    affected_pct = round(
        ratios["yellow_pct"] + ratios["brown_pct"] + ratios["dark_spot_pct"] + ratios["white_patch_pct"],
        1,
    )

    # Honest preliminary confidence (never 95%+ from heuristic scan!)
    if key == "healthy":
        confidence = round(min(0.68, max(0.45, ratios["healthy_green_pct"] / 100.0)), 2)
    else:
        confidence = round(min(0.66, max(0.38, affected_pct / 115.0)), 2)

    severity = profile["severity"]
    if key != "healthy":
        if affected_pct >= 55:
            severity = "high"
        elif affected_pct >= 28:
            severity = "moderate"
        else:
            severity = "low"

    crop_meta = get_crop_meta(crop_hint)
    crop_en = crop_meta["name_en"] if crop_meta else (crop_hint.strip() or "Crop (unspecified)")
    crop_te = crop_meta["name_te"] if crop_meta else (crop_hint.strip() or "పంట (పేర్కొనబడలేదు)")
    crop_hi = crop_meta["name_hi"] if crop_meta else (crop_hint.strip() or "फसल (निर्दिष्ट नहीं)")

    age_int = int(crop_age) if str(crop_age).strip().isdigit() else None

    return {
        "is_demo": True,
        "provider": "pillow_4layer_screening",
        "crop_id": crop_meta["id"] if crop_meta else "",
        "crop_name_en": crop_en,
        "crop_name_te": crop_te,
        "crop_name_hi": crop_hi,
        "plant_part": plant_part or "leaf",
        "disease_key": key,
        "disease_name_en": profile["name_en"],
        "disease_name_te": profile["name_te"],
        "disease_name_hi": profile["name_hi"],
        "confidence": confidence,
        "severity": severity,
        "affected_pct": affected_pct,
        "image_ratios": ratios,
        "regions": regions[:6],
        "sections_en": profile["sections_en"],
        "sections_te": profile["sections_te"],
        "sections_hi": profile["sections_hi"],
        "farmer_friendly_en": profile["friendly_en"],
        "farmer_friendly_te": profile["friendly_te"],
        "farmer_friendly_hi": profile["friendly_hi"],
        "stage_tip_en": get_crop_stage_tip(age_int, "en"),
        "stage_tip_te": get_crop_stage_tip(age_int, "te"),
        "stage_tip_hi": get_crop_stage_tip(age_int, "hi"),
    }
