"""Countries and country groups: the only list of geographic codes. The regions are those of AGENTS.md, section 5."""
from dataclasses import dataclass

REGIONS = {"NA": "North America", "SA": "South America", "AF": "Africa", "AS": "Asia", "OC": "Australia and Oceania",
           "EU": "EU", "NE": "Non-EU Europe", "HR": "Croatia", "YU": "Ex-Yugoslavia", "RI": "Ring"}


@dataclass(frozen=True)
class Geo:
    code: str       # ISO 3166 two letters, or the name of a group
    iso3: str       # ISO 3166 three letters, empty for a group
    name: str
    regions: tuple


# code, ISO3, regions, name
_TABLE = """
AD AND NE Andorra
AE ARE AS United Arab Emirates
AF AFG AS Afghanistan
AG ATG NA Antigua and Barbuda
AL ALB NE+RI Albania
AM ARM AS Armenia
AO AGO AF Angola
AR ARG SA Argentina
AS ASM OC American Samoa
AT AUT EU+RI Austria
AU AUS OC Ashmore and Cartier Is.
AW ABW NA Aruba
AZ AZE AS Azerbaijan
BA BIH NE+YU Bosnia and Herzegovina
BB BRB NA Barbados
BD BGD AS Bangladesh
BE BEL EU Belgium
BF BFA AF Burkina Faso
BG BGR EU+RI Bulgaria
BH BHR AS Bahrain
BI BDI AF Burundi
BJ BEN AF Benin
BM BMU NA Bermuda
BN BRN AS Brunei
BO BOL SA Bolivia
BR BRA SA Brazil
BS BHS NA The Bahamas
BT BTN AS Bhutan
BW BWA AF Botswana
BY BLR NE Belarus
BZ BLZ NA Belize
CA CAN NA Canada
CD COD AF DR Congo
CF CAF AF Central African Republic
CG COG AF Republic of the Congo
CH CHE NE Switzerland
CI CIV AF Ivory Coast
CL CHL SA Chile
CM CMR AF Cameroon
CN CHN AS China
CO COL SA Colombia
CR CRI NA Costa Rica
CU CUB NA Cuba
CV CPV AF Cape Verde
CW CUW NA Curaçao
CY CYP EU Cyprus
CZ CZE EU Czechia
DE DEU EU Germany
DJ DJI AF Djibouti
DK DNK EU Denmark
DM DMA NA Dominica
DO DOM NA Dominican Republic
DZ DZA AF Algeria
EC ECU SA Ecuador
EE EST EU Estonia
EG EGY AF Egypt
ER ERI AF Eritrea
ES ESP EU Spain
ET ETH AF Ethiopia
FI FIN EU Finland
FJ FJI OC Fiji
FM FSM OC Micronesia
FO FRO NE Faroe Islands
FR FRA EU France
GA GAB AF Gabon
GB GBR NE United Kingdom
GD GRD NA Grenada
GE GEO AS Georgia
GH GHA AF Ghana
GL GRL NA Greenland
GM GMB AF The Gambia
GN GIN AF Guinea
GQ GNQ AF Equatorial Guinea
GR GRC EU+RI Greece
GT GTM NA Guatemala
GU GUM OC Guam
GW GNB AF Guinea-Bissau
GY GUY SA Guyana
HK HKG AS Hong Kong
HN HND NA Honduras
HR HRV EU+HR+YU Croatia
HT HTI NA Haiti
HU HUN EU+RI Hungary
ID IDN AS Indonesia
IE IRL EU Ireland
IL ISR AS Israel
IM IMN NE Isle of Man
IN IND AS India
IQ IRQ AS Iraq
IR IRN AS Iran
IS ISL NE Iceland
IT ITA EU+RI Italy
JM JAM NA Jamaica
JO JOR AS Jordan
JP JPN AS Japan
KE KEN AF Kenya
KG KGZ AS Kyrgyzstan
KH KHM AS Cambodia
KI KIR OC Kiribati
KM COM AF Comoros
KN KNA NA St. Kitts and Nevis
KP PRK AS North Korea
KR KOR AS South Korea
KW KWT AS Kuwait
KY CYM NA Cayman Islands
KZ KAZ AS Kazakhstan
LA LAO AS Laos
LB LBN AS Lebanon
LC LCA NA Saint Lucia
LI LIE NE Liechtenstein
LK LKA AS Sri Lanka
LR LBR AF Liberia
LS LSO AF Lesotho
LT LTU EU Lithuania
LU LUX EU Luxembourg
LV LVA EU Latvia
LY LBY AF Libya
MA MAR AF Morocco
MC MCO NE Monaco
MD MDA NE Moldova
ME MNE NE+YU Montenegro
MF MAF NA Saint Martin
MG MDG AF Madagascar
MH MHL OC Marshall Islands
MK MKD NE+YU North Macedonia
ML MLI AF Mali
MM MMR AS Myanmar
MN MNG AS Mongolia
MO MAC AS Macau
MP MNP OC Northern Mariana Islands
MR MRT AF Mauritania
MT MLT EU Malta
MU MUS AF Mauritius
MV MDV AS Maldives
MW MWI AF Malawi
MX MEX NA Mexico
MY MYS AS Malaysia
MZ MOZ AF Mozambique
NA NAM AF Namibia
NC NCL OC New Caledonia
NE NER AF Niger
NG NGA AF Nigeria
NI NIC NA Nicaragua
NL NLD EU Netherlands
NO NOR NE Norway
NP NPL AS Nepal
NR NRU OC Nauru
NZ NZL OC New Zealand
OM OMN AS Oman
PA PAN NA Panama
PE PER SA Peru
PF PYF OC French Polynesia
PG PNG OC Papua New Guinea
PH PHL AS Philippines
PK PAK AS Pakistan
PL POL EU Poland
PR PRI NA Puerto Rico
PS PSE AS Palestine
PT PRT EU Portugal
PW PLW OC Palau
PY PRY SA Paraguay
QA QAT AS Qatar
RO ROU EU+RI Romania
RS SRB NE+YU Serbia
RU RUS NE Russia
RW RWA AF Rwanda
SA SAU AS Saudi Arabia
SB SLB OC Solomon Islands
SC SYC AF Seychelles
SD SDN AF Sudan
SE SWE EU Sweden
SG SGP AS Singapore
SI SVN EU+YU Slovenia
SK SVK EU Slovakia
SL SLE AF Sierra Leone
SM SMR NE San Marino
SN SEN AF Senegal
SO SOM AF Somalia
SR SUR SA Suriname
SS SSD AF South Sudan
ST STP AF Sao Tome and Principe
SV SLV NA El Salvador
SX SXM NA Sint Maarten
SY SYR AS Syria
SZ SWZ AF Eswatini
TC TCA NA Turks and Caicos Islands
TD TCD AF Chad
TG TGO AF Togo
TH THA AS Thailand
TJ TJK AS Tajikistan
TL TLS AS East Timor
TM TKM AS Turkmenistan
TN TUN AF Tunisia
TO TON OC Tonga
TR TUR NE+AS Turkey
TT TTO NA Trinidad and Tobago
TV TUV OC Tuvalu
TW TWN AS Taiwan
TZ TZA AF Tanzania
UA UKR NE Ukraine
UG UGA AF Uganda
US USA NA United States
UY URY SA Uruguay
UZ UZB AS Uzbekistan
VC VCT NA St. Vincent and the Grenadines
VE VEN SA Venezuela
VG VGB NA British Virgin Islands
VI VIR NA U.S. Virgin Is.
VN VNM AS Vietnam
VU VUT OC Vanuatu
WS WSM OC Samoa
XK XKX NE+YU Kosovo
YE YEM AS Yemen
ZA ZAF AF South Africa
ZM ZMB AF Zambia
ZW ZWE AF Zimbabwe
"""
_GROUPS = {"WORLD": "World", "EA": "Euro area", "EU": "European Union", "OECD": "OECD", "G7": "G7", "G20": "G20",
           "ADV": "Advanced economies", "EMG": "Emerging economies"}

GEO = {}
for _line in _TABLE.split("\n"):
    if _line:
        _c, _i, _r, _n = _line.split(" ", 3)
        GEO[_c] = Geo(_c, _i, _n, tuple(REGIONS[x] for x in _r.split("+")))
for _c, _n in _GROUPS.items():
    GEO[_c] = Geo(_c, "", _n, ("EU",) if _c in ("EA", "EU") else ())

EU = tuple(c for c, g in GEO.items() if "EU" in g.regions and g.iso3)
EXYU = tuple(c for c, g in GEO.items() if "Ex-Yugoslavia" in g.regions)
RING = tuple(c for c, g in GEO.items() if "Ring" in g.regions)
# Euro area members at 2026-01-01. Eurostat and ECB also publish the group itself (code EA here).
EURO = tuple("AT BE BG CY DE EE ES FI FR GR HR IE IT LT LU LV MT NL PT SI SK".split())


# European regions (NUTS 2024): level 2 for all countries, level 3 for the counties of Croatia
_NUTS = """
AL01 Veri
AL02 Qender
AL03 Jug
AT11 Burgenland
AT12 Niederösterreich
AT13 Wien
AT21 Kärnten
AT22 Steiermark
AT31 Oberösterreich
AT32 Salzburg
AT33 Tirol
AT34 Vorarlberg
BA01 Federacija Bosne i Hercegovine
BA02 Republika Srpska
BA03 Brčko District BiH
BE10 Région de Bruxelles-Capitale
BE21 Prov. Antwerpen
BE22 Prov. Limburg (BE)
BE23 Prov. Oost-Vlaanderen
BE24 Prov. Vlaams-Brabant
BE25 Prov. West-Vlaanderen
BE31 Prov. Brabant wallon
BE32 Prov. Hainaut
BE33 Prov. Liège
BE34 Prov. Luxembourg (BE)
BE35 Prov. Namur
BG31 Severozapaden
BG32 Severen tsentralen
BG33 Severoiztochen
BG34 Yugoiztochen
BG41 Yugozapaden
BG42 Yuzhen tsentralen
CH01 Région lémanique
CH02 Espace Mittelland
CH03 Nordwestschweiz
CH04 Zürich
CH05 Ostschweiz
CH06 Zentralschweiz
CH07 Ticino
CY00 Kýpros
CZ01 Praha
CZ02 Střední Čechy
CZ03 Jihozápad
CZ04 Severozápad
CZ05 Severovýchod
CZ06 Jihovýchod
CZ07 Střední Morava
CZ08 Moravskoslezsko
DE11 Stuttgart
DE12 Karlsruhe
DE13 Freiburg
DE14 Tübingen
DE21 Oberbayern
DE22 Niederbayern
DE23 Oberpfalz
DE24 Oberfranken
DE25 Mittelfranken
DE26 Unterfranken
DE27 Schwaben
DE30 Berlin
DE40 Brandenburg
DE50 Bremen
DE60 Hamburg
DE71 Darmstadt
DE72 Gießen
DE73 Kassel
DE80 Mecklenburg-Vorpommern
DE91 Braunschweig
DE92 Hannover
DE93 Lüneburg
DE94 Weser-Ems
DEA1 Düsseldorf
DEA2 Köln
DEA3 Münster
DEA4 Detmold
DEA5 Arnsberg
DEB1 Koblenz
DEB2 Trier
DEB3 Rheinhessen-Pfalz
DEC0 Saarland
DED2 Dresden
DED4 Chemnitz
DED5 Leipzig
DEE0 Sachsen-Anhalt
DEF0 Schleswig-Holstein
DEG0 Thüringen
DK01 Hovedstaden
DK02 Sjælland
DK03 Syddanmark
DK04 Midtjylland
DK05 Nordjylland
EE00 Eesti
EL30 Attiki
EL41 Voreio Aigaio
EL42 Notio Aigaio
EL43 Kriti
EL51 Anatoliki Makedonia, Thraki
EL52 Kentriki Makedonia
EL53 Dytiki Makedonia
EL54 Ipeiros
EL61 Thessalia
EL62 Ionia Nisia
EL63 Dytiki Elláda
EL64 Sterea Elláda
EL65 Peloponnisos
ES11 Galicia
ES12 Principado de Asturias
ES13 Cantabria
ES21 País Vasco
ES22 Comunidad Foral de Navarra
ES23 La Rioja
ES24 Aragón
ES30 Comunidad de Madrid
ES41 Castilla y León
ES42 Castilla-La Mancha
ES43 Extremadura
ES51 Cataluña
ES52 Comunitat Valenciana
ES53 Illes Balears
ES61 Andalucía
ES62 Región de Murcia
ES63 Ciudad de Ceuta
ES64 Ciudad de Melilla
ES70 Canarias
FI19 Länsi-Suomi
FI1B Helsinki-Uusimaa
FI1C Etelä-Suomi
FI1D Pohjois- ja Itä-Suomi
FI20 Åland
FR10 Ile-de-France
FRB0 Centre — Val de Loire
FRC1 Bourgogne
FRC2 Franche-Comté
FRD1 Basse-Normandie
FRD2 Haute-Normandie
FRE1 Nord-Pas de Calais
FRE2 Picardie
FRF1 Alsace
FRF2 Champagne-Ardenne
FRF3 Lorraine
FRG0 Pays de la Loire
FRH0 Bretagne
FRI1 Aquitaine
FRI2 Limousin
FRI3 Poitou-Charentes
FRJ1 Languedoc-Roussillon
FRJ2 Midi-Pyrénées
FRK1 Auvergne
FRK2 Rhône-Alpes
FRL0 Provence-Alpes-Côte d’Azur
FRM0 Corse
FRY1 Guadeloupe
FRY2 Martinique
FRY3 Guyane
FRY4 La Réunion
FRY5 Mayotte
HR02 Panonska Hrvatska
HR03 Jadranska Hrvatska
HR05 Grad Zagreb
HR06 Sjeverna Hrvatska
HU11 Budapest
HU12 Pest
HU21 Közép-Dunántúl
HU22 Nyugat-Dunántúl
HU23 Dél-Dunántúl
HU31 Észak-Magyarország
HU32 Észak-Alföld
HU33 Dél-Alföld
IE04 Northern and Western
IE05 Southern
IE06 Eastern and Midland
ITC1 Piemonte
ITC2 Valle d’Aosta
ITC3 Liguria
ITC4 Lombardia
ITF1 Abruzzo
ITF2 Molise
ITF3 Campania
ITF4 Puglia
ITF5 Basilicata
ITF6 Calabria
ITG1 Sicilia
ITG2 Sardegna
ITH1 Provincia Autonoma di Bolzano
ITH2 Provincia Autonoma di Trento
ITH3 Veneto
ITH4 Friuli-Venezia Giulia
ITH5 Emilia-Romagna
ITI1 Toscana
ITI2 Umbria
ITI3 Marche
ITI4 Lazio
LT01 Sostinės regionas
LT02 Vidurio ir vakarų Lietuvos regionas
LU00 Luxembourg
LV00 Latvija
ME00 Crna Gora
MK00 Severna Makedonija
MT00 Malta
NL11 Groningen
NL12 Friesland (NL)
NL13 Drenthe
NL21 Overijssel
NL22 Gelderland
NL23 Flevoland
NL32 Noord-Holland
NL34 Zeeland
NL35 Utrecht
NL36 Zuid-Holland
NL41 Noord-Brabant
NL42 Limburg (NL)
NO02 Innlandet
NO06 Trøndelag
NO07 Nord-Norge
NO08 Oslo og Viken
NO09 Agder og Sør-Østlandet
NO0A Vestlandet
NO0B Svalbard og Jan Mayen
PL21 Małopolskie
PL22 Śląskie
PL41 Wielkopolskie
PL42 Zachodniopomorskie
PL43 Lubuskie
PL51 Dolnośląskie
PL52 Opolskie
PL61 Kujawsko-pomorskie
PL62 Warmińsko-mazurskie
PL63 Pomorskie
PL71 Łódzkie
PL72 Świętokrzyskie
PL81 Lubelskie
PL82 Podkarpackie
PL84 Podlaskie
PL91 Warszawski stołeczny
PL92 Mazowiecki regionalny
PT11 Norte
PT15 Algarve
PT19 Centro (PT)
PT1A Grande Lisboa
PT1B Península de Setúbal
PT1C Alentejo
PT1D Oeste e Vale do Tejo
PT20 Região Autónoma dos Açores
PT30 Região Autónoma da Madeira
RO11 Nord-Vest
RO12 Centru
RO21 Nord-Est
RO22 Sud-Est
RO31 Sud-Muntenia
RO32 Bucureşti-Ilfov
RO41 Sud-Vest Oltenia
RO42 Vest
RS11 City of Belgrade
RS12 Autonomous Province of Vojvodina
RS21 Region Šumadije i Zapadne Srbije
RS22 Region Južne i Istočne Srbije
SE11 Stockholm
SE12 Östra Mellansverige
SE21 Småland med öarna
SE22 Sydsverige
SE23 Västsverige
SE31 Norra Mellansverige
SE32 Mellersta Norrland
SE33 Övre Norrland
SI03 Vzhodna Slovenija
SI04 Zahodna Slovenija
SK01 Bratislavský kraj
SK02 Západné Slovensko
SK03 Stredné Slovensko
SK04 Východné Slovensko
XK00 Kosovo
HR021 Bjelovarsko-bilogorska županija
HR022 Virovitičko-podravska županija
HR023 Požeško-slavonska županija
HR024 Brodsko-posavska županija
HR025 Osječko-baranjska županija
HR026 Vukovarsko-srijemska županija
HR027 Karlovačka županija
HR028 Sisačko-moslavačka županija
HR031 Primorsko-goranska županija
HR032 Ličko-senjska županija
HR033 Zadarska županija
HR034 Šibensko-kninska županija
HR035 Splitsko-dalmatinska županija
HR036 Istarska županija
HR037 Dubrovačko-neretvanska županija
HR050 Grad Zagreb
HR061 Međimurska županija
HR062 Varaždinska županija
HR063 Koprivničko-križevačka županija
HR064 Krapinsko-zagorska županija
HR065 Zagrebačka županija
"""
for _line in _NUTS.split("\n"):
    if _line:
        _c, _n = _line.split(" ", 1)
        GEO[_c] = Geo(_c, "", _n, GEO[{"EL": "GR", "UK": "GB"}.get(_c[:2], _c[:2])].regions)


def eurostat(code):
    """The Eurostat name of a country code."""
    return {"GR": "EL", "GB": "UK", "EU": "EU27_2020"}.get(code, code)
