# Waste taxonomy

The research dictionary is version 0.1.0. Material, stream, physical state, source, handling, recyclability, contamination and segregation remain independent attributes. A Plastic match says nothing about a local recycling pathway.

## Material hierarchy

| Material | Subcategories |
| --- | --- |
| Organic | Food scraps, Fruit peels, Vegetable peels, Garden waste, Leaves, Agricultural plant residue, Cooked food waste, Other biodegradable organic material |
| Plastic | PET, HDPE, PVC, LDPE, PP, PS, Multilayer packaging, Plastic bottles, Plastic containers, Plastic films, Plastic bags, Other plastic, Unidentified plastic |
| Paper and cardboard | Newspaper, Office paper, Books, Magazines, Cardboard, Paper packaging, Mixed paper, Other paper products |
| Glass | Clear glass, Coloured glass, Glass bottles, Glass containers, Broken glass, Other glass |
| Metal | Aluminium, Steel, Ferrous metal, Non-ferrous metal, Metal cans, Other metal |
| Textile | Clothing, Cotton, Synthetic textile, Fabric scraps, Textile footwear, Other textile |
| Electronic waste | Mobile devices, Chargers, Cables, Small electronic appliances, Computer accessories, Other electronic equipment |
| Sanitary waste | Diapers, Sanitary products, Other sanitary waste |
| Domestic hazardous waste | Paint containers, Chemical containers, Household batteries, Cleaning chemical residues, Other potentially hazardous household material |
| Construction and demolition waste | Bricks, Concrete, Tiles, Sand, Rubble, Other construction materials |
| Rubber | No fixed subcategories |
| Wood | No fixed subcategories |
| Ceramic | No fixed subcategories |
| Inert waste | No fixed subcategories |
| Mixed waste | No fixed subcategories |
| Residual waste | No fixed subcategories |
| Special waste | No fixed subcategories |
| Batteries | No fixed subcategories |
| Unknown | No fixed subcategories |
| Other | No fixed subcategories |

## Separate streams

| Stream | Source forms |
| --- | --- |
| Wet | wet, wet waste, गीला कचरा, ஈரக் கழிவு |
| Dry | dry, dry waste, सूखा कचरा, உலர் கழிவு |
| Biodegradable | biodegradable, biodegradable waste |

## Hindi and Tamil aliases

| Original | Material or subtype |
| --- | --- |
| प्लास्टिक | Plastic |
| कागज | Paper and cardboard |
| कागज़ | Paper and cardboard |
| काँच | Glass |
| कांच | Glass |
| धातु | Metal |
| जैविक कचरा | Organic |
| பிளாஸ்டிக் | Plastic |
| காகிதம் | Paper and cardboard |
| கண்ணாடி | Glass |
| உலோகம் | Metal |
| உணவுக் கழிவு | Food scraps |

## Review and extend

Exact dictionary and approved aliases can assign a material. Phrase and fuzzy evidence can require review. Keep original descriptions and see `category_match_method`, `category_similarity_score`, `category_suggestion` and `category_review_required`. A similarity score measures spelling, independent of regulatory classification.

For verified spellings add `categories.aliases`. To replace the hierarchy use a versioned local file under `categories.taxonomy` or inline `categories.custom` as shown below. A custom dictionary replaces the bundled materials. Every alias must target a listed material or subtype.

```yaml
categories:
  custom:
    version: "local-1"
    materials:
      Plastic: [PET]
    aliases:
      Bottle grade PET: PET
```
