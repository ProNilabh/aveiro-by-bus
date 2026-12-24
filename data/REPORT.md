# Data report

Generated 2026-12-24 by `scripts/make_report.py`. It lists every correction made while reading the official timetables, every cell that could not be read with certainty, every stop placed by an approximation rule, and everything that did not match.

Release 0.11.1 (2026-12-24).

Which source decides what: the Aveirobus timetable PDFs for lines, times, day types and validity dates, always; `official_stop_names.txt` for spellings; the operator's GTFS export shared by the Câmara Municipal de Aveiro (section 6) for which stop of a pair a line calls at, stop positions, route lines and times at stops with no printed time; OpenStreetMap for the map, the campus, and the few stops and routes the export does not have.

The site also carries the BusWay lines that serve Aveiro. They are not read from PDFs: every BusWay stop and time comes unchanged from BusWay's own public timetable data (section 7). Fares come from the two operators' fare tables (section 8).

## Lines on the site

Aveirobus (the BusWay lines are listed in section 7):

| Line | PDF | Read from | Valid from (as printed) | Directions | Stops | Tables | Columns | Trips in GTFS | Uncertain cells |
|---|---|---|---|---|---|---|---|---|---|
| 1 | aveirobus_media_6.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 89 | 4 | 36 | 36 | 0 |
| 2 | aveirobus_media_7.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 80 | 4 | 41 | 41 | 0 |
| 3 | aveirobus_media_8.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 100 | 4 | 33 | 39 | 0 |
| 4 | aveirobus_media_9.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 124 | 4 | 53 | 53 | 0 |
| 5 | aveirobus_media_10.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 55 | 4 | 32 | 32 | 0 |
| 6 | aveirobus_media_11.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 78 | 4 | 28 | 28 | 0 |
| 7 | aveirobus_media_12.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 69 | 4 | 25 | 25 | 0 |
| 8 | aveirobus_media_13.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 77 | 4 | 45 | 45 | 0 |
| 10 | aveirobus_media_14.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 98 | 4 | 41 | 45 | 0 |
| 11 | aveirobus_media_15.pdf | text layer | 2026-09-13 | 2 | 18 | 4 | 48 | 48 | 0 |
| 12 | aveirobus_media_16.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 38 | 2 | 5 | 5 | 0 |
| Azul | aveirobus_media_17.pdf | text layer | 2026-10-01 | 1 | 21 | 2 | 34 | 34 | 0 |
| Verde | aveirobus_media_18.pdf | text layer | 2026-10-01 | 1 | 23 | 2 | 34 | 34 | 0 |
| Ferry | aveirobus_media_19.pdf | text layer | 2024-05-01 | 2 | 2 | 4 | 52 | 52 | 0 |

- **1**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **2**: "1.ª edição de fevereiro de 2026. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **3**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **4**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **5**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **6**: "1.ª edição de fevereiro de 2026. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **7**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **8**: "1.ª edição de fevereiro de 2026. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **10**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **11**: "2.ª edição de setembro de 2026. Em vigor a partir de 13 de setembro de 2026. Este horário anula e substitui os horários anteriormente publicados."
- **12**: "1ª edição de junho de 2025. Em vigor a partir de 1 de junho de 2025. Este horário anula e substitui os anteriormente publicados."
- **Azul**: "1.ª edição de outubro de 2026. Em vigor a partir de 1 de outubro de 2026. Este horário anula e substitui os anteriormente publicados."
- **Verde**: "1.ª edição de outubro de 2026. Em vigor a partir de 1 de outubro de 2026. Este horário anula e substitui os anteriormente publicados."
- **Ferry**: "1ª edição de março de 2025. Em vigor a partir de 1 de maio de 2024. Este horário anula e substitui os anteriormente publicados."

## 1. Reading corrections

### Line 2 (aveirobus_media_7.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Av, Dr. L. Peixinho - Capitania B` | `Av. Dr. Lourenço Peixinho - Capitania B` | printed differently from the official list |
| stop diagram | `Junta de Freguesia de Glóna A` | `Junta de Freguesia de Glória A` | OCR misread, corrected against the image |
| stop diagram | `Av, Dr. Mário Sacramento - C. Saúde B` | `Av. Dr. Mário Sacramento - Centro Saúde B` | printed differently from the official list |
| stop diagram | `R. João G. Neto / Arrôtas` | `R. João Gonçalves Neto / Arrôtas` | printed differently from the official list |
| stop diagram | `R. João G. Neto / Praceta do Portela` | `R. João Gonçalves Neto / Praceta do Portela` | printed differently from the official list |
| stop diagram | `R. João G. Neto / Travessa da Cabreira` | `R. João Gonçalves Neto / Travessa da Cabreira` | printed differently from the official list |
| stop diagram | `Av. Dr. Mário Sacramento - C. Saúde A` | `Av. Dr. Mário Sacramento - Centro Saúde A` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania A` | `Av. Dr. Lourenço Peixinho - Capitania A` | printed differently from the official list |
| stop diagram | `R. Luis de Camões B` | `R. Luís de Camões B` | printed differently from the official list |
| timetable row | `R. Luis G. Carvalho` | `R. Luís G. Carvalho` | printed differently from the official list |
| timetable row | `Caçadores 10 -Sé` | `Caçadores 10 - Sé` | printed differently from the official list |

### Line 3 (aveirobus_media_8.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Estrada Nova / Q? do Loureiro A` | `Estrada Nova / Qtª do Loureiro A` | OCR misread, corrected against the image |
| stop diagram | `R. Fontainhas / S. Urbanos CMA A` | `R. Fontainhas / Serviços Urbanos CMA A` | printed differently from the official list |
| stop diagram | `R.J.F.Casal1 A` | `R. J. F. Casal 1 A` | OCR misread, corrected against the image |
| stop diagram | `Av. Dr. L. Peixinho - Capitania B` | `Av. Dr. Lourenço Peixinho - Capitania B` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania A` | `Av. Dr. Lourenço Peixinho - Capitania A` | printed differently from the official list |
| stop diagram | `Qtª das Cardadeiras` | `Qtª. Cardadeiras` | printed differently from the official list |
| stop diagram | `R.J.F. Casal 1 B` | `R. J. F. Casal 1 B` | printed differently from the official list |
| stop diagram | `R.J. F. Antiga Casal B` | `R. J. F. Antiga Casal B` | printed differently from the official list |
| stop diagram | `R. Fontainhas / S. Urbanos CMA B` | `R. Fontainhas / Serviços Urbanos CMA B` | printed differently from the official list |

### Line 4 (aveirobus_media_9.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `R. do Fomo` | `R. do Forno` | OCR misread, corrected against the image |
| stop diagram | `Av. Dr. L. Peixinho - Capitania B` | `Av. Dr. Lourenço Peixinho - Capitania B` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania A` | `Av. Dr. Lourenço Peixinho - Capitania A` | printed differently from the official list |
| stop diagram | `Azurva / Cacleira B` | `Azurva / Cacieira B` | OCR misread, corrected against the image |

### Line 5 (aveirobus_media_10.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Colégio D. José` | `Colégio D. José I` | OCR misread, corrected against the image |
| stop diagram | `Av. Dr. L. Peixinho - Capitania B` | `Av. Dr. Lourenço Peixinho - Capitania B` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania A` | `Av. Dr. Lourenço Peixinho - Capitania A` | printed differently from the official list |
| stop diagram | `R. do Viso2 B` | `R. do Viso 2 B` | OCR misread, corrected against the image |

### Line 6 (aveirobus_media_11.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `R. Conselheiro Amaldo Vidal A` | `R. Conselheiro Arnaldo Vidal A` | OCR misread, corrected against the image |
| stop diagram | `J. de Freguesia de Santa Joana` | `Junta de Freguesia de Santa Joana` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania B` | `Av. Dr. Lourenço Peixinho - Capitania B` | printed differently from the official list |
| stop diagram | `Av. Dr. L. Peixinho - Capitania A` | `Av. Dr. Lourenço Peixinho - Capitania A` | printed differently from the official list |
| stop diagram | `R. Conselheiro Amaldo Vidal B` | `R. Conselheiro Arnaldo Vidal B` | OCR misread, corrected against the image |

### Line 7 (aveirobus_media_12.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Esgueira - Caramona` | `Esgueira - Carramona` | OCR misread, corrected against the image |
| stop diagram | `Av. 25 de Abril - Esc. Mário Sacramento B` | `Av. 25 de Abril - Escola Mário Sacramento B` | printed differently from the official list |
| stop diagram | `Av. Dr. Mário Sacramento - C. Saúde B` | `Av. Dr. Mário Sacramento - Centro Saúde B` | printed differently from the official list |
| stop diagram | `R. Fominhos 2 B` | `R. Forninhos 2 B` | OCR misread, corrected against the image |
| stop diagram | `R. Fominhos 1 B` | `R. Forninhos 1 B` | OCR misread, corrected against the image |
| stop diagram | `R. Fominhos 1 A` | `R. Forninhos 1 A` | OCR misread, corrected against the image |
| stop diagram | `R. Fominhos 2 A` | `R. Forninhos 2 A` | OCR misread, corrected against the image |
| stop diagram | `Av. Dr. Mário Sacramento - C. Saúde A` | `Av. Dr. Mário Sacramento - Centro Saúde A` | printed differently from the official list |
| stop diagram | `Av. 25 de Abril - Esc. Mário Sacramento A` | `Av. 25 de Abril - Escola Mário Sacramento A` | printed differently from the official list |
| stop diagram | `Caçadores 10 -Sé` | `Caçadores 10 - Sé` | printed differently from the official list |
| stop diagram | `Esgueira - Pelounnho` | `Esgueira - Pelourinho` | OCR misread, corrected against the image |
| timetable row | `Colégio D. José` | `Colégio D. José I` | OCR misread, corrected against the image |

### Line 8 (aveirobus_media_13.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Cruz. S. Bemardo A` | `Cruz. S. Bernardo A` | OCR misread, corrected against the image |
| stop diagram | `Av. 25 de Abril - Esc.Mário Sacramento A` | `Av. 25 de Abril - Escola Mário Sacramento A` | printed differently from the official list |
| stop diagram | `Caçadores 10 -Sé` | `Caçadores 10 - Sé` | printed differently from the official list |
| stop diagram | `Av. 25 de Abril - Esc. Mário Sacramento B` | `Av. 25 de Abril - Escola Mário Sacramento B` | printed differently from the official list |
| stop diagram | `Cruz. S. Bemardo B` | `Cruz. S. Bernardo B` | OCR misread, corrected against the image |

### Line 10 (aveirobus_media_14.pdf)

Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. "OCR misread" means the image shows the official spelling and only the text recognition got it wrong; "printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.

| Where | Read from the image | Official name used | Kind |
|---|---|---|---|
| stop diagram | `Arquivo Distntal A` | `Arquivo Distrital A` | OCR misread, corrected against the image |
| stop diagram | `Capitão Lebre / Julio Catarino A` | `Capitão Lebre / Júlio Catarino A` | printed differently from the official list |
| stop diagram | `Av. 25 de Abril - Esc. Mário Sacramento A` | `Av. 25 de Abril - Escola Mário Sacramento A` | printed differently from the official list |
| stop diagram | `R. Luis G. Carvalho` | `R. Luís G. Carvalho` | printed differently from the official list |
| stop diagram | `Av. 25 de Abril - Esc. Mário Sacramento B` | `Av. 25 de Abril - Escola Mário Sacramento B` | printed differently from the official list |
| stop diagram | `Igreja Quintas B` | `Igreja Quintãs B` | printed differently from the official list |
| stop diagram | `Igreja Quintás A` | `Igreja Quintãs A` | printed differently from the official list |
| stop diagram | `R. Eng. Silvestre Cunha` | `R Eng. Silvestre Cunha` | printed differently from the official list |
| timetable row | `Coimbrao A` | `Coimbrão A` | printed differently from the official list |

### Line 11 (aveirobus_media_15.pdf)

Names printed differently from the official list (the official spelling is used on the site):

| Printed in the PDF | Official name used | Note |
|---|---|---|
| T. Rodoviário de Aveiro (Cais 1) | Terminal Rodoviário de Aveiro (Cais 1) | abbreviation or punctuation |

### Line Ferry (aveirobus_media_19.pdf)

Names printed differently from the official list (the official spelling is used on the site):

| Printed in the PDF | Official name used | Note |
|---|---|---|
| S. JACINTO | S. Jacinto | capitals and "(FERRY)" suffix on the timetable |
| FORTE DA BARRA (FERRY) | Forte da Barra | capitals and "(FERRY)" suffix on the timetable |

## 2. Uncertain cells

None. Every time cell was read with certainty.

## 3. Stop positions that are not certain

549 stops in total: 538 with the official position from the operator's GTFS export (section 6), 1 more from that export under an older stop name (3.0), 8 found in OpenStreetMap by name, 0 taken from an OpenStreetMap stop point by order (3.1), 0 set by hand, 2 placed by an approximation rule (3.2), 0 without a position.

Everything in 3.0, 3.1 and 3.2 is drawn on the map with a dashed outline, marked on the stop page, and listed in `tools/place-stops.html`, where each one can be confirmed or moved by tapping the map.

### 3.0 From the export, under an older stop name

| Stop | Official code | In the export | Why it is taken to be this stop |
|---|---|---|---|
| Av. 5 de Outubro A | 040038 | export stop "Av. 5 de Outubro" | The timetable edition in force prints this stop with an A/B letter; the export (older) has one stop with this street name, and it lies on the line's path on this side. To be confirmed on the ground. |

### 3.1 Taken from an OpenStreetMap stop point by order, not by name

None.

### 3.2 Placed by an approximation rule

Rules: **opposite** = across the road from the other side of the same stop. **street** = the stop is named after a street, so it is placed where the route runs along that street. **timing** = placed along the route between its neighbours in proportion to the printed times. **interpolated** = evenly spaced between its neighbours (no printed times to go by). All are 7 m to the right of the road centre line in the direction of travel.

| Stop | Rule | Detail | Lines |
|---|---|---|---|
| Av. 5 de Outubro B | opposite | across the road from Av. 5 de Outubro A, whose position is the operator's stop "Av. 5 de Outubro" in the GTFS export of August 2026 | 11 |
| Escola EB23 de Aradas | timing | placed along the route between Escola Primária Bom Sucesso A and Largo Acácio Rosa A in proportion to the printed times | 10 |

## 4. Things that did not match

### 4.1 Stop names against the official list

- **Av. 5 de Outubro A**: the official list has "Av. 5 de Outubro" with no A/B. The timetable prints both sides, so the site keeps the letter.
- **Av. 5 de Outubro B**: the official list has "Av. 5 de Outubro" with no A/B. The timetable prints both sides, so the site keeps the letter.

### 4.2 A/B letters: OpenStreetMap against the timetable

The A/B letter on the site comes from the timetable and, where the operator's GTFS export names the stop, from the export (6.2); never from OpenStreetMap. This list covers the 8 stops whose position still comes from OpenStreetMap.

For these the OpenStreetMap `ref` tag carries the other letter:

| Stop on the site | OpenStreetMap point | OSM ref |
|---|---|---|
| Alameda / Igreja A | node/5405381395 | B |

### 4.3 Stops with no printed time (shown with ≈)

- Line 1 to Escolas de Santiago: R. Bartolomeu Conde, Estrada da Refer / Casa do Povo A, Lavadouros de Sarrazola A, R. Dr. Marques da Costa / R. da Cruz A, Sarrazola - R. da Cruz A, R. da Igreja A, Vilarinho A, R. Chão dos Ralos A, R. 25 Abril A, R. José Dias Santos A, Largo da Fonte A, R. Dr. Manuel da Silva A, R. da Floresta A, Monte do Paço A, Vero A, R. das Flores A, Arrocheira A, Capela da Alumieira A, R. da Liberdade 3 A, R. da Liberdade 2 A, R. da Liberdade 1 A, Ponte das Agras A, R. Luís de Camões A, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Nova de Santiago A
- Line 1 to EB23 Rio Novo Príncipe: Mercado de Santiago, R. Nova de Santiago B, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, R. Luís de Camões B, Ponte das Agras B, R. da Liberdade 1 B, R. da Liberdade 2 B, R. da Liberdade 3 B, Capela da Alumieira B, Arrocheira B, R. das Flores B, Vero B, Monte do Paço B, R. da Floresta B, R. Dr. Manuel da Silva B, Largo da Fonte B, R. José Dias Santos B, R. 25 Abril B, R. Chão dos Ralos B, Vilarinho B, R. da Igreja B, Sarrazola - R. da Cruz B, R. Dr. Marques da Costa / R. da Cruz B, R. Dr. Marques da Costa, Estrada da Refer / Casa do Povo B, Campo de Futebol Estrela Azul A
- Line 2 to Capela de Aradas A: Correguinha, João Padeiro A, Navigator, Bombeiros da Celulose, Campo de Futebol Estrela Azul, Urbanização Nova de Cacia A, 109 / Atalaia A, Estradas de Portugal A, R. Nossa Srª. das Necessidades, Ponte das Agras A, R. Luís de Camões A, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Bombeiros Velhos A, Junta de Freguesia de Glória A, Eucalipto B, Qtª do Canha B, Escola Primária Aradas, R. João Gonçalves Neto / Arrôtas, R. João Gonçalves Neto / Praceta do Portela, R. João Gonçalves Neto / Travessa da Cabreira, Antiga Casa do Povo, R. Direita / R. do Abreu, Correio de Aradas, Tanques de Aradas A
- Line 2 to Vale Caseiro: Tanques de Aradas B, Escola Primária Aradas, R. João Gonçalves Neto / Arrôtas, R. João Gonçalves Neto / Praceta do Portela, R. João Gonçalves Neto / Travessa da Cabreira, Antiga Casa do Povo, R. Direita / R. do Abreu, Correio de Aradas, Tanques de Aradas A, Qtª do Canha A, Eucalipto A, Av. Dr. Mário Sacramento - Centro Saúde A, Junta de Freguesia de Glória B, R. Bombeiros Velhos B, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, R. Luís de Camões B, Ponte das Agras B, Qtª de Santo António, Rotunda dos Hipermercados, Qtª do Simão, Estradas de Portugal B, 109 / Atalaia B, Correguinha, João Padeiro B, Navigator, Bombeiros da Celulose, Campo de Futebol Estrela Azul, Urbanização Nova de Cacia
- Line 3 to Travessa Eucalipto: R. Bartolomeu Conde, Campo de Futebol Estrela Azul, Urbanização Nova de Cacia A, R. Amadeu do Vale 2 A, R. Amadeu do Vale 1 A, João Padeiro A, R. da Liberdade / R. da Paz A, Estrada Nova / Qtª do Loureiro A, Cemitério de Taboeira A, R. da Infância A, Qtª da Condessa A, Capela de S. Pedro A, R. Vale do Covo A, R. Fontainhas / Serviços Urbanos CMA A, Zona Industrial 3 A, Zona Industrial 2 A, Zona Industrial 1 A, R. J. F. Casal - Bombas A, R. J. F. Antiga Casal A, R. J. F. Casal 1 A, Hipermercados 1 A, Hipermercados 2 A, Casa das Framboesas, Gen. Costa Cascais A, Igreja de Esgueira A, Fonte de Esgueira, Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Nova de Santiago A, Escolas de Santiago
- Line 3 to EB23 Rio Novo Príncipe: Eucalipto A, Mercado de Santiago, R. Nova de Santiago B, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho, Igreja de Esgueira B, Gen. Costa Cascais B, R. de São Bartolomeu, Qtª. Cardadeiras, Hipermercados 2 B, Hipermercados 1 B, R. J. F. Casal 1 B, R. J. F. Antiga Casal B, R. J. F. Casal - Bombas B, Zona Industrial 1 B, Zona Industrial 2 B, Zona Industrial 3 B, R. Fontainhas / Serviços Urbanos CMA B, R. Vale do Covo B, Capela de S. Pedro B, Qtª da Condessa B, R. da Infância B, Cemitério de Taboeira B, Estrada Nova / Qtª do Loureiro B, R. da Liberdade, João Padeiro B, R. Amadeu do Vale 1 B, R. Amadeu do Vale 2 B, Urbanização Nova de Cacia B
- Line 4 to Escolas de Santiago: Sanguinheira A, Cruzeiro do Carregal A, São Paio A, R. das Rodas / Igreja A, R. das Rodas A, Retiro de Salomão A, Campo das Poças A, Alminhas da Taipa A, Taipa 1 A, Taipa 2 A, Taipa 3 A, Capela da Taipa A, R. Nossa Srª das Dores / Carcavelos A, Polivalente Eirol A, Parque Desportivo A, Horta A, São Sebastião A, Igreja de Eixo A, R. do Forno, R. José Estevão 2, Qtª São Francisco, Cilha da Sardinha, R. José Estevão / Viela do Canto, R. José Estevão 1, Igreja de Eixo A, Benfeitas A, Alaguela A, Areosa A, Areosa 1 A, R. da Ribeira A, Azurva / Cacieira A, Escolas Velhas Azurva A, Urb. Azurva A, Urbi-Vouga / Alagoas A, R. 1º de Maio / Alagoas A, R. 31 de Janeiro / Planalto A, R. 31 de Janeiro / Laranjeiras A, R. 31 de Janeiro / Griné A, Tanques de Esgueira A, Gen. Costa Cascais A, Igreja de Esgueira A, Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Nova de Santiago A
- Line 4 to R. Direita do Carregal B: Mercado de Santiago, R. Nova de Santiago B, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho, Igreja de Esgueira B, Gen. Costa Cascais B, Tanques de Esgueira B, R. 31 de Janeiro / Griné B, R. 31 de Janeiro / Laranjeiras B, R. 31 de Janeiro / Planalto B, R. 1º de Maio / Alagoas B, Urbi-Vouga / Alagoas B, Urb. Azurva B, Escolas Velhas Azurva B, Azurva / Cacieira B, R. da Ribeira B, Areosa B, Alaguela B, Benfeitas B, R. do Forno, Campo do Monte, R. José Estevão 2, Qtª São Francisco, Cilha da Sardinha, R. José Estevão / Viela do Canto, R. José Estevão 1, Igreja de Eixo A, Igreja de Eixo B, São Sebastião B, Horta B, Parque Desportivo B, Polivalente Eirol B, R. Nossa Srª das Dores / Carcavelos B, Capela da Taipa B, Taipa 3 B, Taipa 2 B, Taipa 1 B, Alminhas da Taipa B, Campo das Poças B, Retiro de Salomão B, R. das Rodas B, R. das Rodas / Igreja B, São Paio B, Cruzeiro do Carregal B, Sanguinheira B
- Line 5 to Escolas de Santiago: R. 8 de Dezembro, R. do Barreiro A, R. Solposto / Igreja A, R. do Viso 2 A, Caião A, Gen. Costa Cascais A, Fonte de Esgueira, Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Nova de Santiago A
- Line 5 to Colégio D. José I: Mercado de Santiago, R. Nova de Santiago B, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho, Gen. Costa Cascais B, Caião B, R. do Viso 2 B, R. Solposto / Igreja B, R. do Barreiro B, R. Molareira
- Line 6 to Escolas de Santiago: R. Melões 1, R. Melões / Fonte, R. Melões / Granja de Cima, R. Picoto / Carrajoa, R. Picoto, Picoto / Urbanização, Largo da Feira A, R. Conselheiro Arnaldo Vidal A, Rego da Venda A, R. Maritona 1 A, R. Maritona 2 A, R. do Marco A, R. Anselmo Neto A, Campinhos Misericórdia A, R. dos Campinhos Sul A, R. dos Campinhos Norte A, R. Solposto A, R. Solposto / Igreja A, Santa Joana, R. D. João Evangelista Lima Vidal A, Patela A, Capela de São Geraldo A, Guarda Fiscal / ISCIA A, Pontão Nó Central B, Forca - Túnel B, Av. Dr. Lourenço Peixinho - Oita B, Av. Santa Joana B, Conservatório B, Av. da Universidade A, R. Nova de Santiago A
- Line 6 to Escolas Velhas Oliveirinha A: Mercado de Santiago, R. Nova de Santiago A, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, Forca - Túnel A, Pontão Nó Central A, Guarda Fiscal / ISCIA B, Capela de São Geraldo B, Patela B, R. D. João Evangelista Lima Vidal B, R. de São Brás, Capela de S. Brás, R. dos Campinhos Norte B, R. dos Campinhos Sul B, Campinhos Misericórdia B, R. Anselmo Neto B, R. do Marco B, R. Maritona 2 B, R. Maritona 1 B, Rego da Venda B, R. Conselheiro Arnaldo Vidal B, R. Melões 1, R. Melões / Fonte, R. Melões / Granja de Cima, R. Picoto / Carrajoa, R. Picoto, Picoto / Urbanização, Largo da Feira B, Largo da Feira A
- Line 7 to Colégio D. José I: Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, R. do Brejo B, Santa Eufémia B, Escola Areias de Vilar B, Areais B, R. Padre Américo B, Patela B, R. Forninhos 2 B, R. Forninhos 1 B, R. das Quintas B, R. da Qtª do Torto / R. Azenha da Moita B, Qtª do Torto / Chão do Além B, Qtª das Rosas B, Capela de S. Romão B, R. da Azenha 3 B
- Line 7 to Fonte de Esgueira: R. da Azenha / R. de S. João, R. da Azenha 3 A, Capela de S. Romão A, Qtª das Rosas A, Qtª do Torto / Chão do Além A, R. da Qtª do Torto / R. Azenha da Moita A, R. das Quintas A, R. Forninhos 1 A, R. Forninhos 2 A, Patela A, R. Padre Américo A, Areais A, Escola Areias de Vilar A, Santa Eufémia A, R. do Brejo A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 8 to Fonte de Esgueira: Póvoa do Valado de Cima, R. Direita Póvoa do Valado, Trav. do Chaimite, R. do Chaimite, Cafelada 1, Cafelada 2, Bica, R. de Aveiro, Nossa Senhora de Fátima, R. da Arrôta, São Tomé A, Costa do Valado 1 A, Costa do Valado 2 A, Gândara A, Bico da Gândara A, R. Cega / Travessa do Marco A, R. Cega A, Igreja de S. Bernardo A, Qtª do Meu Sonho A, Santa Eufémia A, R. do Caseiro A, Cruz. S. Bernardo A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 8 to São Bento - Póvoa do Valado B: Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, Av. Dr. Mário Sacramento - Centro Saúde B, Cruz. S. Bernardo B, R. do Caseiro B, Santa Eufémia B, Qtª do Meu Sonho B, Igreja de S. Bernardo B, R. Cega B, R. Cega / Travessa do Marco B, Bico da Gândara B, Gândara B, Costa do Valado 2 B, Costa do Valado 1 B, São Tomé B, Póvoa do Valado de Cima, R. Direita Póvoa do Valado, Trav. do Chaimite, R. do Chaimite, Cafelada 1, Cafelada 2, Bica, R. de Aveiro, Nossa Senhora de Fátima, R. da Arrôta
- Line 10 to Fonte de Esgueira: R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, Largo da Capela de Verba, R. Direita de Verba, R. do Lameirão A, R. da Charca A, Cabeço Quintãs B, R. do Lamarão B, R. da Charca B, Estação da Luz, R. Direita 2, R. Direita 1, R. de Aveiro - Quintãs A, Fonte Velha A, R. Direita / R. da Estação A, Capela Qtª do Picado A, Escolas Qtª do Picado A, Qtª do Picado, R. Direita / R. do Beato A, Centro de Saúde Aradas A, Arquivo Distrital A, Escola Primária Bom Sucesso A, Largo Acácio Rosa A, Senhora das Dores A, Capitão Lebre / Júlio Catarino A, Botafogo A, 109 / Verdemilho A, 109 / Sacobão A, Av. Dr. Mário Sacramento - Centro Saúde A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Escola Jaime Magalhães Lima B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 10 to Verba B: Esgueira - Carramona, Esgueira - Luciano de Castro A, Escola Jaime Magalhães Lima A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, Av. Dr. Mário Sacramento - Centro Saúde B, 109 / Sacobão B, 109 / Verdemilho B, Botafogo B, Capitão Lebre / Júlio Catarino B, Senhora das Dores B, Largo Acácio Rosa B, Escola Primária Bom Sucesso B, Arquivo Distrital B, Centro de Saúde Aradas B, R. Direita / R. do Beato B, R. Direita / R. dos Louros, Escolas Qtª do Picado B, Capela Qtª do Picado B, R. Direita / R. da Estação B, Fonte Velha B, R. de Aveiro - Quintãs B, Cabeço Quintãs B, R. do Lamarão B, R. da Charca B, Estação da Luz, R. Direita 2, R. Direita 1, R. do Lameirão B, R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, Largo da Capela de Verba, R. Direita de Verba
- Line 11 to Universidade - Crasto: Av. 5 de Outubro B, Av. Santa Joana B, Universidade - Antiga Reitoria A, Universidade - Pavilhão A
- Line 11 to Terminal Rodoviário de Aveiro (Cais 1): Universidade - Pavilhão B, Universidade - Antiga Reitoria B, Av. Santa Joana A, Av. 5 de Outubro A
- Line 12 to EB23 Castro Matoso B: R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, R. Direita de Verba, R. do Lameirão A, R. da Charca A, R. do Lamarão A, Cabeço Quintãs A, Alameda / Igreja A, R. Direita / R. do Sol A, Gândara B
- Line 12 to Verba B: Gândara A, R. Direita / R. do Sol B, Alameda / Igreja B, Cabeço Quintãs B, R. do Lamarão B, R. da Charca B, R. do Lameirão B, R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, R. Direita de Verba

In `stop_times.txt` they have `timepoint=0`, and `time_source` says where the minute comes from: `pdf` printed (6970), `feed` the operator's GTFS export (9445), `est` estimated (855). An export time is used only on a trip that exists in the export, between two printed times that the export has at the same minute, and only when the export's times fit between them in order. Estimates are interpolated between the nearest known times, in proportion to distance along the route, and rounded down to the minute.

### 4.4 Placement notes

About the stops that are still placed from OpenStreetMap or by an approximation rule, and about the routes traced on OpenStreetMap.

- Line 11: Terminal Rodoviário de Aveiro (Cais 1) is not on the street network the route was traced on (53 m from the nearest street). The route is joined to the stop by a straight line.
- Line 12 direction 0: the drawn route does not reach Gândara B; its point for that stop is 142 m from the stop. See the notes on that line in 4.5.
- Line 12 direction 1: the drawn route does not reach Gândara A; its point for that stop is 56 m from the stop. See the notes on that line in 4.5.

### 4.5 Notes on individual lines

**Line 1**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.

**Line 2**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 0, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.
- Weekday table towards Vale Caseiro, 8th column: the PDF prints 15:39 at Escola Jaime Magalhães Lima B and 15:52 at Olho de Água B (13 minutes; every other trip takes 1 to 3). Kept exactly as printed.

**Line 3**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 1, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.

**Line 4**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 1, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.
- Printed note: "Nos serviços que iniciam ou terminam na R. Direita do Carregal, as paragens entre R. do Forno e a R. José Estevão não são servidas". Applied to every trip that calls at R. Direita do Carregal: the stops R. do Forno, R. José Estevão 2, Qtª São Francisco, Cilha da Sardinha, R. José Estevão / Viela do Canto and R. José Estevão 1 are left out of those trips (Campo do Monte and the second Eixo - Praça J. Magalhães Lima A are already printed with a dash).
- Unclear, decided conservatively: the second "Igreja de Eixo A" of the diagram (the one on the way back from the loop) is also left out of the Carregal trips, because it sits between the skipped loop and a stop printed with a dash. The PDF does not say.
- The weekday columns are not in time order in the PDF (a 07:48 departure from EB1 de Eixo is printed before the 07:20 one). The site sorts departures by time; the data keeps the printed column numbers.
- Weekday table towards R. Direita do Carregal B, the school-days column (17:05 from EB1 de Eixo): no call at either Eixo - Praça stop; the stops between EB23 de Eixo and Escola de Eirol B that are not in the Eixo loop get estimated times.

**Line 5**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 0, weekday block: the last 2 columns of the PDF grid have only dashes (no trips) and are not transcribed.

**Line 6**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Towards Escolas Velhas Oliveirinha A, three weekday trips have a dash at Granja - Bica and take 2 minutes from Escolas Velhas Oliveirinha B to Cruzeiro da Feira (the trips through Granja take 7). They cannot run the Granja loop in 2 minutes, so the loop stops (R. Melões 1, R. Melões / Fonte, R. Melões / Granja de Cima, R. Picoto / Carrajoa, R. Picoto, Picoto / Urbanização) are left out of those trips. This is a deduction from the printed times, not something the PDF states.
- The operator's GTFS export of August 2026 confirms that deduction and shows those three trips calling at Largo da Feira B between Escolas Velhas Oliveirinha B and Cruzeiro da Feira. The stop diagram does not list that stop; it was added for those trips in version 0.1.0.
- Weekday table towards Escolas Velhas Oliveirinha A, 2nd column: 08:52 at Escolas Solposto B and 09:05 at Escolas Velhas Oliveirinha B (13 minutes; other trips take 8 or 9). Kept exactly as printed.

**Line 7**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 0, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.

**Line 8**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 0, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.

**Line 10**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Direction 1, weekday block: the last column of the PDF grid has only dashes (no trips) and is not transcribed.
- Towards Fonte de Esgueira the timetable has a row "Igreja Quintãs B" (first stop of the trips that start in Quintãs) that the stop diagram for this direction does not show. It was added to the stop list just before R. de José Rosas and is only served by the trips that print a time for it.
- Towards Fonte de Esgueira, the trips that start at Igreja Quintãs B also call at Cabeço Quintãs B, R. do Lamarão B and R. da Charca B before R. de José Rosas (the same road as in the other direction). The stop diagram for this direction does not show them. They come from the operator's GTFS export of August 2026, in which all ten such trips (six on weekdays, four at weekends) call there; trips that come from Verba do not. Added in version 0.1.0.
- Towards Verba B the timetable has a row "Escola EB23 de Aradas" (two school-day trips) that the stop diagram for this direction does not show. It was added between Largo Acácio Rosa B and Escola Primária Bom Sucesso B, mirroring its place in the other direction, and is only served by the trips that print a time for it.
- Towards Verba B, trips that continue to Verba have dashes at R. de José Rosas and Igreja Quintãs A. The three stops printed between those two in the diagram (Estação da Luz, R. Direita 2, R. Direita 1) are left out of those trips; Cabeço Quintãs B, R. do Lamarão B, R. da Charca B and R. do Lameirão B are kept, because they lie on the only road between Quintãs and Verba. This is a deduction, not something the PDF states.
- Weekday table towards Verba B, 12th column: 20:33 at Verba A, then 20:50 at R. do Rossio (17 minutes; other trips take 5 or 6). Kept exactly as printed.

**Line 12**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.
- Gândara A and Gândara B, not settled: this line is not in the operator's GTFS export, so nothing official says where it stops. The site shows the stops of that name from the export. Those are the stops Line 8 calls at, on the road from Costa do Valado, and they are 56 and 73 m from this line's own road (R. da Gândara). OpenStreetMap has two stop points named Gândara at the junction of the two roads, 80 to 117 m from the official ones, mapped as stops of Line 12. Line 12 may therefore have its own pair of stops with the same name, as Patela has for Lines 6 and 7. The drawn route follows R. da Gândara and does not pass the two stop markers. To be checked on the ground or with the Câmara. Noted in version 0.1.0.

**Line Ferry**

- The validity line is copied exactly as printed: "1ª edição de março de 2025. Em vigor a partir de 1 de maio de 2024."
- Times are printed with a dot (7.40); they are stored as printed and read as 07:40.
- BusWay line 36 (the connection to Aveiro city) belongs to another operator and is not included.

### 4.6 Campus buildings and places

55 entries from the legend of the UA campus map, plus 4 other places. 41 are positioned on an OpenStreetMap building, 10 have an approximate position taken from the campus drawing (fitted to the matched buildings: median error 10 m, largest 28 m), 1 without a position, and 3 outside Aveiro.

| Map code | Name | Position | How |
|---|---|---|---|
| 3 | CESAM; CICECO; TEMA; Instituto Confúcio; Gabinete dos Antigos Reitores | OpenStreetMap | OpenStreetMap building "Centro de Estudos de Ambiente e do Mar", identified by where the number sits on the campus map |
| 20 | Escola Superior de Tecnologia e Gestão de Águeda | outside Aveiro | Not in Aveiro (Águeda, about 20 km). This network does not go there. |
| 26 | Departamento de Biologia | OpenStreetMap | OpenStreetMap building "Departamento de Biologia - Herbário e Laboratórios", identified by where the number sits on the campus map |
| 31 | Fábrica Centro Ciência Viva; NokiaSiemens | none | In the city centre, not on the campus. No map position yet: the OpenStreetMap extract has no building with this name. The Verde line has a stop called "Ciência Viva". |
| 34 | Escola Superior de Design, Gestão e Tecnologia da Produção Aveiro-Norte | outside Aveiro | Not in Aveiro (Oliveira de Azeméis, about 40 km). This network does not go there. |
| 36 | ECOMARE - Laboratório para a Inovação e Sustentabilidade dos Recursos Biológicos Marinhos da Universidade de Aveiro | outside Aveiro | Not in Aveiro (Gafanha da Nazaré, about 10 km). This network does not go there. |
| 37 | CESAM – Centro de Estudos do Ambiente e do Mar | OpenStreetMap | OpenStreetMap building "Cesam", identified by where the number sits on the campus map |
| 41 | SUA - Sintético da Universidade de Aveiro | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| C | Residência de Docentes, Funcionários e Estudantes de Pós-graduação | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| D | IDAD – Instituto de Ambiente e Desenvolvimento | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| I | GRETUA – Grupo Experimental de Teatro da UA | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| K | Pista de Atletismo | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| L | Ponte Pedonal | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| O | Estação Meteorológica | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| Q | Auditório e Sala de Exposições Mestre Hélder Castanheira; Centro de Estudos de Jazz | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| R | Jardim da Ciência | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |
| S | Marinha Santiago da Fonte | approximate | no OpenStreetMap building with this name or letter; position estimated from the campus map drawing (about 10 to 30 m off) |

All other campus entries match an OpenStreetMap building by its number, letter or name.

### 4.7 Fare zones

Every Aveirobus stop has a zone, taken from the stop diagram of its line timetable (the Z1/Z2 markers; ZF for the ferry): 290 stops in Zone 1, 257 in Zone 2 and 2 on the ferry. No stop has two different zones in two timetables. The 681 stops that only BusWay uses have no zone: BusWay's fare table has none.

The places where a line passes from one zone to the other were compared with the official network map (`aveirobus_media_21.pdf`, "1.ª edição de outubro de 2026. Em vigor a partir de novembro de 2026."), which shades the Zone 1 area. Checked by eye on 2026-12-18:

| Line | Last Zone 2 stop | First Zone 1 stop | Network map |
|---|---|---|---|
| 1 | Escolas de Póvoa do Paço | Largo da Fonte | same place |
| 2 | 109 / Depósito de Cacia | Estradas de Portugal | same place |
| 3 | R. Fontainhas / Serviços Urbanos CMA | Zona Industrial 4 | same place |
| 4 | Azurva (Pontão A17) | Urbi-Vouga / Alagoas | same place |
| 6 | R. dos Campinhos Norte | Escolas Solposto | same place |
| 8 | Cruz Alta | Junta de Freguesia de São Bernardo | same place |
| 10 | Coimbrão | Centro de Saúde Aradas | same place |

Line 3: The network map labels the Zona Industrial stops as one, 'Zona Industrial', inside the shaded Zone 1 area, and draws R. Fontaínhas / Serv. Urb. CMA, R. Vale do Covo, Taboeira and Capela de S. Pedro outside it, next to its 'ZONA 2 / ZONA 1' label. The Line 3 timetable (1.ª edição de junho de 2025) puts the zone marker one stop pair further out, between Taboeira and R. Vale do Covo, in both directions. The site follows the map here: see `corrected`.

Stops whose zone the site takes **from the network map instead of the timetable**. The transcription of the timetable is left as printed; the build puts the map's zone in the site data and in GTFS (`zone_id`) and keeps the printed one beside it (`zone_timetable`). The stop page and the legend of the line say which document says what.

- R. Fontainhas / Serviços Urbanos CMA A, R. Fontainhas / Serviços Urbanos CMA B, R. Vale do Covo A, R. Vale do Covo B: Zone 1 in the line 3 timetable, Zone 2 on the network map, which the site follows since 2026-12-19. The network map (the newer of the two documents, in force from November 2026) draws both stops in Zone 2. Decided by the site's owner on 19 December 2026 after sending the map again; the two stops were shown as 'Zone 1 or 2' in version 0.6.0.

**The dotted line on the map** between Zone 1 and Zone 2 is not an official boundary. Aveirobus publishes no map of the zones with real coordinates (its network map is a diagram), so the line is worked out from the stops by `scripts/lib_zones.py`: it runs halfway between the nearest Zone 1 stop and the nearest Zone 2 stop, so that every stop is on its own side. It is drawn only where both zones have a stop within 1200 m, and its corners are rounded over 40 m. Length: 19.4 km in 1 piece(s). `scripts/validate.py` (check 14) works it out again and checks that it passes between every Zone 1 and Zone 2 stop less than 1 km apart.

## 5. Day types and the calendar

Feed window: 2026-12-01 to 2027-08-31. Outside it the site says it has no data.

| Service | Printed day type | Footnote | Days it runs in the window |
|---|---|---|---|
| SUN_ACAD | Domingos ou 2.ª feira se feriado | Realiza-se no período entre o 2.º domingo de setembro e até 30 de junho | 30 |
| WD | Dias úteis |  | 188 |
| WD_E | Dias úteis | Escolar – período coincidente com o calendário escolar em vigor | 108 |
| WD_J | Dias úteis | Realiza-se apenas do início da época escolar até 30 de junho | 144 |
| WD_NE | Dias úteis | Só fora do período escolar (nos dias escolares o serviço inclui mais paragens) | 80 |
| WD_Q | Dias úteis | Escolar 4.ª e 6.ª feira – realiza-se à 4.ª e 6.ª feira no período coincidente com o calendário escolar em vigor | 44 |
| WD_S1 | Dias úteis |  (trips that do not run on the special days of 5.1) | 186 |
| WD_T | Dias úteis | Escolar 2.ª, 3.ª e 5.ª feira – realiza-se à 2.ª, 3.ª e 5.ª feira no período coincidente com o calendário escolar em vigor | 64 |
| WD_XAUG | Dias úteis (exceto agosto) |  | 166 |
| WD_XAUG_S1 | Dias úteis (exceto agosto) |  (trips that do not run on the special days of 5.1) | 164 |
| WE | Fim de semana e feriados |  | 86 |
| WE_S1 | Fim de semana e feriados |  (trips that do not run on the special days of 5.1) | 84 |

Assumptions (all can be changed in `data/source/calendar.json`):

- Public holidays are Portugal's 13 mandatory national holidays plus Aveiro's municipal holiday, 12 May (Santa Joana). Carnival Tuesday is optional and is treated as a normal day. Holidays in the window: 2026-12-01 (Restauração da Independência), 2026-12-08 (Imaculada Conceição), 2026-12-25 (Natal), 2027-01-01 (Ano Novo), 2027-03-26 (Sexta-feira Santa), 2027-03-28 (Domingo de Páscoa), 2027-04-25 (Dia da Liberdade), 2027-05-01 (Dia do Trabalhador), 2027-05-12 (Feriado Municipal de Aveiro (Santa Joana)), 2027-05-27 (Corpo de Deus), 2027-06-10 (Dia de Portugal), 2027-08-15 (Assunção de Nossa Senhora).
- "Dias úteis" = Monday to Friday except those holidays. "Fim-de-semana e feriados" = Saturdays, Sundays and those holidays.
- "Domingos ou 2.ª feira se feriado" is read as: runs on Sunday, except when the Monday is a public holiday, in which case it runs on that Monday instead. No Monday in the current window is a holiday, so this reading changes nothing yet.
- School year 2026/2027 (Despacho n.º 8368/2024, de 25 de julho, alterado pelos Despachos n.º 9989/2025 e n.º 10430/2026): terms 2026-09-11 to 2026-12-15; 2027-01-04 to 2027-03-19; 2027-04-05 to 2027-06-11; breaks inside terms 2027-02-08 to 2027-02-10.
  - Classes started between 11 and 15 September 2026 (each school chose); 11 September is used. Secondary science-humanities courses started on 21 September 2026. Both dates are before the feed window, so they change nothing in the current data.
  - Classes end on 4 June 2027 (years 9, 11, 12), 11 June 2027 (years 5-8, 10) and 30 June 2027 (pre-school, years 1-4). 11 June is used for 'Escolar' trips.

### 5.1 Days changed by a notice from Aveirobus

Listed in `data/source/calendar.json` under `special_days`. A trip that does not run on such a day keeps its place in the line timetable; the trip planner and the stop pages leave it out on that day.

**Aveirobus notice 'Horários de 24, 25, 31 de dezembro e 1 de janeiro', dated 3 December 2026**

- 2026-12-25: 12 of the 136 trips of that day run (Line Ferry 12).
- 2027-01-01: 12 of the 136 trips of that day run (Line Ferry 12).
- 2026-12-24: 278 of the 342 trips of that day run.
- 2026-12-31: 278 of the 342 trips of that day run.

Last departures (the same on 2026-12-24 and 2026-12-31). Each time in the notice was matched to exactly one trip of the weekday timetable; the trips of the same line and direction that start later do not run.

| Line | Direction | Last departure in the notice | Printed in the timetable | Trips that do not run (start time, from) |
|---|---|---|---|---|
| 1 | 0 | 18:30 EB23 Rio Novo Príncipe | yes | 19:20 EB23 Rio Novo Príncipe; 20:20 EB23 Rio Novo Príncipe; 21:20 EB23 Rio Novo Príncipe |
| 1 | 1 | 18:25 R. de Ovar - Urbanização Santiago | yes | 19:20 R. de Ovar - Urbanização Santiago; 20:10 R. de Ovar - Urbanização Santiago; 21:10 R. de Ovar - Urbanização Santiago; 22:20 R. de Ovar - Urbanização Santiago |
| 2 | 1 | 18:35 R. Dr. Mário Sacramento A | yes | 18:55 Capela de Aradas B; 19:50 Capela de Aradas B; 21:16 Capela de Aradas B; 22:45 R. Dr. Mário Sacramento A |
| 2 | 0 | 18:20 Monte Cacia | yes | 19:14 Monte Cacia; 20:40 Monte Cacia; 22:05 Monte Cacia |
| 3 | 0 | 18:14 R. do Padrão A | yes | 19:25 R. do Padrão A; 21:25 R. do Padrão A; 23:10 R. do Padrão A |
| 3 | 1 | 18:33 Travessa Eucalipto (the notice calls it "Eucalipto B") | yes | 20:08 Travessa Eucalipto; 22:08 Travessa Eucalipto |
| 4 | 0 | 18:35 EB1 de Eixo | yes | 19:20 EB1 de Eixo; 19:50 R. Direita do Carregal A; 21:40 EB1 de Eixo; 22:10 R. Direita do Carregal A |
| 4 | 1 | 18:30 R. de Ovar - Urbanização Santiago | yes | 19:20 R. de Ovar - Urbanização Santiago; 20:10 R. de Ovar - Urbanização Santiago; 21:00 R. de Ovar - Urbanização Santiago; 22:30 R. de Ovar - Urbanização Santiago; 23:30 R. de Ovar - Urbanização Santiago |
| 5 | 0 | 18:05 Colégio D. José I | yes | 19:05 Colégio D. José I; 20:30 Colégio D. José I |
| 5 | 1 | 18:35 R. de Ovar - Urbanização Santiago | yes | 20:00 R. de Ovar - Urbanização Santiago |
| 6 | 0 | 17:45 Escolas Velhas Oliveirinha B | yes | 19:15 Escolas Velhas Oliveirinha B |
| 6 | 1 | 18:35 R. de Ovar - Urbanização Santiago | yes | 20:00 R. de Ovar - Urbanização Santiago |
| 7 | 0 | 18:25 Fonte de Esgueira | yes | 20:00 Fonte de Esgueira |
| 7 | 1 | 19:05 Colégio D. José I | yes | 20:45 Colégio D. José I |
| 8 | 0 | 19:12 São Bento - Póvoa do Valado A | yes | 20:50 São Bento - Póvoa do Valado A; 22:20 São Bento - Póvoa do Valado A |
| 8 | 1 | 18:35 Fonte de Esgueira | yes | 20:10 Fonte de Esgueira; 21:40 Fonte de Esgueira; 23:10 Fonte de Esgueira |
| 10 | 0 | 18:02 Verba A | yes | 19:04 Verba A; 20:45 Verba A; 22:46 Igreja Quintãs B |
| 10 | 1 | 18:20 Fonte de Esgueira | yes | 19:20 Fonte de Esgueira; 20:00 Fonte de Esgueira; 21:40 Fonte de Esgueira; 23:25 Fonte de Esgueira |
| 11 | 0 | 17:23 Terminal Rodoviário de Aveiro (Cais 1) | yes | 18:00 Terminal Rodoviário de Aveiro (Cais 1); 18:40 Terminal Rodoviário de Aveiro (Cais 1) |
| 11 | 1 | 17:41 Universidade - Crasto | yes | 18:18 Universidade - Crasto; 18:58 Universidade - Crasto |
| Azul | 0 | 18:00 Terminal Rodoviário de Aveiro (Cais 2) | yes | 19:10 Terminal Rodoviário de Aveiro (Cais 2); 20:20 Terminal Rodoviário de Aveiro (Cais 2); 21:30 Terminal Rodoviário de Aveiro (Cais 2); 22:40 Terminal Rodoviário de Aveiro (Cais 2) |
| Verde | 0 | 18:35 Terminal Rodoviário de Aveiro (Cais 2) | yes | 19:45 Terminal Rodoviário de Aveiro (Cais 2); 20:55 Terminal Rodoviário de Aveiro (Cais 2); 22:05 Terminal Rodoviário de Aveiro (Cais 2) |
| Ferry | 0 | 18:05 S. Jacinto | yes | 18:45 S. Jacinto; 19:40 S. Jacinto; 22:30 S. Jacinto |
| Ferry | 1 | 18:30 Forte da Barra | yes | 19:15 Forte da Barra; 20:10 Forte da Barra; 23:30 Forte da Barra |

How the notice was read: "os serviços realizar-se-ão sendo que as últimas carreiras serão" is taken to mean that the normal timetable of the day applies up to and including the departure named for each line and direction. Line 12 has no trips on these days (school holidays) and is not in the notice.

## 6. The operator's GTFS export

The Câmara Municipal de Aveiro (Divisão de Mobilidade e Transportes) shared a GTFS export of the Aveirobus network with this project on 2026-12-10. It was made by the operator (AVEIRO TRANSDEV, version 1.0) and covers 2026-08-18 to 2026-09-02: 13 routes, 541 stops, 4114 trips on 16 days, all in the school holidays. It is therefore not used for the timetables: it has no school-day trips, no Line 12, Line 11 on its earlier route and Azul and Verde on their earlier timetable. The raw files are not in this repository; `scripts/import_feed.py` compared them with the transcriptions and kept what follows in `data/source/feed/`.

### 6.1 Printed times checked against the export

Every trip of the transcriptions that runs on a day type the export has (a weekday outside school term, a Saturday) was paired with the export trip sharing the most printed times. "Next trip" means the minute is in the export at the same stop, in the trip the same bus makes next (terminal loops, 6.4).

| Line | In the export as | Trips compared | Paired | Printed times | Same trip, same minute | Same minute, next trip | Not in the export |
|---|---|---|---|---|---|---|---|
| 1 | L01 | 35 | 35 | 490 | 490 | 0 | 0 |
| 2 | L02 | 41 | 41 | 637 | 584 | 50 | 3 |
| 3 | L03 | 33 | 33 | 486 | 443 | 0 | 43 |
| 4 | L04 | 50 | 50 | 707 | 707 | 0 | 0 |
| 5 | L05 | 31 | 31 | 372 | 372 | 0 | 0 |
| 6 | L06 | 28 | 28 | 380 | 350 | 30 | 0 |
| 7 | L07 | 25 | 25 | 375 | 375 | 0 | 0 |
| 8 | L08 | 42 | 42 | 735 | 663 | 72 | 0 |
| 10 | L10 | 38 | 38 | 506 | 478 | 24 | 4 |
| 11 | L11 | timetable changed since the export: stop order only | | | | | |
| 12 |  | not in the export | | | | | |
| Azul | L15 A | timetable changed since the export: stop order only | | | | | |
| Verde | L15 B | timetable changed since the export: stop order only | | | | | |
| Ferry | 00 | 52 | 52 | 104 | 104 | 0 | 0 |
| **All** | | **375** | **375** | **4792** | **4566** | **176** | **50** |

Printed times that are not in the export. Each was read again in the PDF page image: the site shows what is printed, and keeps it.

| Line | Direction | Timetable column | Stop | PDF (on the site) | Export |
|---|---|---|---|---|---|
| 2 | 0 | WD:8 | Rotunda da Pedra Moura | 13:58 | no such call |
| 2 | 0 | WD:8 | Escola das Leirinhas | 14:00 | no such call |
| 2 | 0 | WD:8 | Capela de Aradas A | 14:05 | no such call |
| 3 | 0 | WD:5 | Av. Dr. Lourenço Peixinho - CTT B | 13:02 | 13:03 |
| 3 | 0 | WD:5 | Av. Dr. Lourenço Peixinho - Capitania B | 13:05 | 13:06 |
| 3 | 0 | WD:5 | Caçadores 10 - Misericórdia | 13:08 | 13:09 |
| 3 | 0 | WD:5 | Hospital / Universidade A | 13:11 | 13:12 |
| 3 | 0 | WD:5 | ISCAUA A | 13:13 | 13:14 |
| 3 | 0 | WD:5 | Travessa Eucalipto | 13:16 | 13:17 |
| 3 | 0 | WD:8 | Av. Dr. Lourenço Peixinho - CTT B | 16:52 | 16:53 |
| 3 | 0 | WD:8 | Av. Dr. Lourenço Peixinho - Capitania B | 16:55 | 16:56 |
| 3 | 0 | WD:8 | Caçadores 10 - Misericórdia | 16:58 | 16:59 |
| 3 | 0 | WD:8 | Hospital / Universidade A | 17:01 | 17:02 |
| 3 | 0 | WD:8 | ISCAUA A | 17:03 | 17:04 |
| 3 | 0 | WD:8 | Travessa Eucalipto | 17:06 | 17:07 |
| 3 | 0 | WD:10 | Av. Dr. Lourenço Peixinho - CTT B | 18:38 | 18:40 |
| 3 | 0 | WD:10 | Av. Dr. Lourenço Peixinho - Capitania B | 18:41 | 18:43 |
| 3 | 0 | WD:10 | Caçadores 10 - Misericórdia | 18:43 | 18:45 |
| 3 | 0 | WD:10 | Hospital / Universidade A | 18:47 | 18:49 |
| 3 | 0 | WD:10 | ISCAUA A | 18:49 | 18:51 |
| 3 | 0 | WD:10 | Travessa Eucalipto | 18:51 | 18:53 |
| 3 | 1 | WD:1 | R. do Padrão B | 08:00 | 08:01 |
| 3 | 1 | WD:2 | R. do Padrão B | 09:00 | 09:01 |
| 3 | 1 | WD:4 | Escola Jaime Magalhães Lima B | 11:37 | 11:36 |
| 3 | 1 | WD:4 | Tanques de Esgueira B | 11:41 | 11:40 |
| 3 | 1 | WD:4 | Zona Industrial 4 B | 11:51 | 11:50 |
| 3 | 1 | WD:4 | Taboeira B | 11:56 | 11:55 |
| 3 | 1 | WD:4 | Igreja de Taboeira B | 11:58 | 11:57 |
| 3 | 1 | WD:4 | R. da Liberdade / R. da Paz B | 12:03 | 12:02 |
| 3 | 1 | WD:4 | R. do Padrão B | 12:05 | 12:04 |
| 3 | 1 | WD:5 | R. do Padrão B | 13:18 | 13:19 |
| 3 | 1 | WD:6 | Escola Jaime Magalhães Lima B | 13:43 | 13:42 |
| 3 | 1 | WD:6 | Tanques de Esgueira B | 13:47 | 13:46 |
| 3 | 1 | WD:6 | Zona Industrial 4 B | 13:57 | 13:56 |
| 3 | 1 | WD:6 | Taboeira B | 14:02 | 14:01 |
| 3 | 1 | WD:6 | Igreja de Taboeira B | 14:04 | 14:03 |
| 3 | 1 | WD:6 | R. da Liberdade / R. da Paz B | 14:09 | 14:08 |
| 3 | 1 | WD:6 | R. do Padrão B | 14:11 | 14:10 |
| 3 | 1 | WD:7 | Escola Jaime Magalhães Lima B | 14:43 | 14:42 |
| 3 | 1 | WD:7 | Tanques de Esgueira B | 14:47 | 14:46 |
| 3 | 1 | WD:7 | Zona Industrial 4 B | 14:57 | 14:56 |
| 3 | 1 | WD:7 | Taboeira B | 15:02 | 15:01 |
| 3 | 1 | WD:7 | Igreja de Taboeira B | 15:04 | 15:03 |
| 3 | 1 | WD:7 | R. da Liberdade / R. da Paz B | 15:09 | 15:08 |
| 3 | 1 | WD:7 | R. do Padrão B | 15:11 | 15:10 |
| 3 | 1 | WD:8 | R. do Padrão B | 16:59 | 17:00 |
| 10 | 1 | WD:6 | R. do Rossio | 14:17 | no such call |
| 10 | 1 | WD:6 | Escolas de Nariz | 14:18 | no such call |
| 10 | 1 | WD:6 | Fonte da Vessada | 14:24 | no such call |
| 10 | 1 | WD:6 | Verba B | 14:31 | no such call |

Export trips with no trip of their own on the site:

- Line 2, weekday 21:50 Estação de Aveiro -> 22:04 Monte Cacia. The PDF prints it as the second part of the column that starts earlier, so on the site it is the end of that trip.

### 6.2 Stops: where the export and the PDF diagrams differ

Stop by stop, the paired trips say which official stop (code) each stop of a line is: 869 stop positions were settled by paired trips, 57 by stop order, 57 by name alone, 1 under an older name, and 11 have no official stop.

The export names the other stop of an A/B pair (or the stop without a letter) at these places. The export assigns stops trip by trip from the operator's own system, and its choice is consistent with the direction of travel, so the site uses the export's stop:

| Line | Direction | Stop no. | PDF diagram prints | Export (used on the site) | Official code | Paired trips |
|---|---|---|---|---|---|---|
| 1 | 1 | 46 | Campo de Futebol Estrela Azul A | Campo de Futebol Estrela Azul | 019851 | 18 |
| 2 | 0 | 8 | Urbanização Nova de Cacia A | Urbanização Nova de Cacia | 039854 | 18 |
| 2 | 1 | 46 | João Padeiro B | João Padeiro A | 040606 | 5 |
| 3 | 0 | 4 | Urbanização Nova de Cacia A | Urbanização Nova de Cacia | 039854 | 4 |
| 6 | 1 | 3 | R. Nova de Santiago A | R. Nova de Santiago B | 039927 | 14 |
| 8 | 0 | 18 | Gândara A | Gândara B | 078215 | 21 |
| 8 | 1 | 28 | Gândara B | Gândara A | 078214 | 21 |

- Line 6 direction 0, R. Solposto / Igreja A: the export is not consistent with itself (R. Solposto / Igreja A (078294) on 11 trips; R. Solposto / Igreja B (078062) on 3 trips). The site keeps R. Solposto / Igreja A, as the PDF prints.

One official name, two different stops. The site shows them as two stops and adds the line to the name:

| Name | Stop 1 | Stop 2 | Apart |
|---|---|---|---|
| Patela A | code 078191, Line 6 | code 040721, Line 7 | 556 m |
| Patela B | code 040723, Line 6 | code 078087, Line 7 | 548 m |

Stops added to a line because the export's trips call there and the PDF diagram for that direction does not show them (details in 4.5):

- Line 6 to Escolas Velhas Oliveirinha A: Largo da Feira B
- Line 10 to Fonte de Esgueira: Cabeço Quintãs B
- Line 10 to Fonte de Esgueira: R. do Lamarão B
- Line 10 to Fonte de Esgueira: R. da Charca B

Stops with no official stop in the export (they keep their OpenStreetMap or approximate position): Alameda / Igreja A (Line 12); Alameda / Igreja B (Line 12); Av. 5 de Outubro B (Line 11); Cabeço Quintãs A (Line 12); Escola EB23 de Aradas (Line 10); Estação Quintãs A (Line 12); Estação Quintãs B (Line 12); R. Direita / R. do Sol A (Line 12); R. Direita / R. do Sol B (Line 12); R. do Lamarão A (Line 12).

### 6.3 Times and route lines taken from the export

- Times: of 9379 calls at stops with no printed time on the paired trips, 9150 take the export's minute; 229 keep the estimate because a printed time next to them differs from the export (6.1). Compared with the estimate the site makes without the export (in proportion to distance, rounded down), the export is the same minute at 4404, one minute later at 4244 and one minute earlier at 312; 11 differ by more than three minutes.
- Route lines: on the lines the export has in their current form, the route between two consecutive calls comes from the export for 896 stretches; 4 stretches are not in it and are traced on OpenStreetMap.
- Line 11 is in the export on an earlier route. 11 of its 18 stretches run between two stops that are the same official stops and follow each other directly in the export as well; those are drawn from the export. The other 7 are traced on OpenStreetMap.
- Not in the export at all, so traced on OpenStreetMap: Line 12.
- In the export every stop lies within 15.9 m of the route line of the trips that call there (median 5.0 m).

Stretches not in the export: Line 10, Escola Primária Bom Sucesso A → Escola EB23 de Aradas (no official code); Line 10, Escola EB23 de Aradas → Largo Acácio Rosa A (no official code); Line 10, Largo Acácio Rosa B → Escola EB23 de Aradas (no official code); Line 10, Escola EB23 de Aradas → Escola Primária Bom Sucesso B (no official code).

### 6.4 Terminal loops: one bus, printed in both directions

On Lines 2, 6, 8 and 10 the PDF prints the loop at the end of the line twice: as the last rows of the outward table and as the first rows of the return table. In the export the outward trip ends before the loop and the loop belongs to the return trip. The site keeps both trips as printed, links them (`continues_as` and `block_id` in `trips.txt`), gives the shared stops the same minutes, and lists each bus once on a stop page.

Linked trips: Line 2 15, Line 6 9, Line 8 18, Line 10 9.

Loop runs that the PDF prints and the export does not have (kept as printed):

- Line 10 direction 1: R. das Quintas / Verba … Verba B (19 stops), on one trip.
- Line 2 direction 0: Escola Primária Aradas … Capela de Aradas A (11 stops), on one trip.

### 6.5 Positions: the export against OpenStreetMap and the approximation rules

Before version 0.1.0 every stop position came from OpenStreetMap or from an approximation rule. Those positions are still worked out (`data/source/stop_positions.json`) and are now only the fallback. For the stops that have an official position, this is how far the fallback is from it:

| Fallback source | Stops | Median distance to the official position | More than 50 m | More than 100 m | Largest |
|---|---|---|---|---|---|
| approximation rule | 71 | 164 m | 57 | 48 | 1666 m |
| OpenStreetMap | 466 | 9 m | 57 | 22 | 592 m |

OpenStreetMap stop points more than 50 m from the official position of the stop with that name. The site now uses the official position; one of the two is wrong, the stop has moved, or two stops share the name (as at Patela). Worth a look on the ground, the university stops first:

| Stop | Lines | OpenStreetMap is away by | Found in OpenStreetMap by |
|---|---|---|---|
| Patela A | 7 | 592 m | name |
| Patela B | 7 | 566 m | name |
| R. do Padrão A | 3 | 491 m | order |
| R. do Padrão B | 3 | 461 m | order |
| Zona Industrial 1 B | 3 | 231 m | name |
| Junta de Freguesia de Santa Joana | 6 | 172 m | name |
| Escolas de Nariz | 10, 12 | 164 m | order |
| Campinhos Misericórdia B | 6 | 151 m | name |
| Qtª do Simão | 2 | 149 m | name |
| R. do Chaimite | 8 | 145 m | name |
| Senhora das Dores A | 10 | 140 m | name |
| Universidade - Crasto | 11 | 135 m | name |
| Escolas Velhas Oliveirinha B | 6 | 128 m | name |
| Vale Caseiro | 2 | 124 m | name |
| Botafogo B | 10 | 123 m | name |
| Escolas de Póvoa do Paço A | 1 | 121 m | name |
| R. da Charca B | 10, 12 | 115 m | name |
| R. Melões / Granja de Cima | 6 | 107 m | name |
| R. do Brejo B | 7 | 106 m | name |
| Carregal - Areosa B | 4 | 104 m | name |
| Universidade - Reitoria A | 11 | 102 m | name |
| Gândara A | 12, 8 | 101 m | name |
| Capela de São Geraldo B | 6 | 99 m | name |
| R. do Brejo A | 7 | 99 m | name |
| Gândara B | 12, 8 | 95 m | name |
| Sarrazola - R. da Cruz B | 1 | 94 m | order |
| Verba B | 10, 12 | 92 m | name |
| 109 / Verdemilho B | 10 | 90 m | name |
| R. J. F. Casal - Bombas A | 3 | 88 m | order |
| Universidade - Reitoria B | 11 | 87 m | name |
| R. Direita / R. do Beato B | 10 | 75 m | name |
| Sanguinheira A | 4 | 73 m | name |
| Estrada da Refer / Casa do Povo B | 1 | 72 m | name |
| Cemitério de Taboeira B | 3 | 70 m | name |
| R. Maritona 1 B | 6 | 70 m | name |
| Verba A | 10, 12 | 70 m | name |
| Esgueira - Luciano de Castro A | 1, 10, 2, 3, 4, 5, 7, 8 | 67 m | name |
| R. de São Bartolomeu | 3 | 65 m | name |
| Esgueira - Luciano de Castro B | 1, 10, 2, 3, 4, 5, 7, 8 | 64 m | name |
| R. do Marco B | 6 | 61 m | name |
| R. da Floresta A | 1 | 60 m | name |
| Campo das Poças A | 4 | 60 m | name |
| Escola de Mataduços A | 1 | 59 m | name |
| R. Dr. Marques da Costa / R. da Cruz B | 1 | 57 m | name |
| Escolas Velhas Oliveirinha A | 6 | 57 m | name |
| Qtª do Torto Nascente B | 7 | 57 m | name |
| Estradas de Portugal A | 2 | 56 m | name |
| R. da Liberdade / R. da Paz A | 3 | 56 m | name |
| Requeixo B | 4 | 56 m | name |
| R. Melões / Fonte | 6 | 56 m | name |
| Escola Primária Bom Sucesso B | 10 | 53 m | name |
| Universidade - Santiago A | 11 | 53 m | name |
| Estação de Aveiro | 1, 10, 2, 3, 4, 5, 6, 7, 8 | 52 m | name |
| Universidade - Pavilhão B | 11 | 52 m | name |
| Cemitério de Taboeira A | 3 | 51 m | name |
| R. J. F. Casal 1 B | 3 | 51 m | order |
| Alaguela B | 4 | 51 m | name |

## 7. BusWay

BusWay (Busway-CirAveiro, S.A.) runs the regional buses of the Região de Aveiro. On 19 December 2026 the Câmara Municipal de Aveiro asked for every BusWay line with origin or destination in Aveiro to be on the site, and gave the address of BusWay's public timetable data: `https://gtfs.itbusway.eu/GTFS_CIRA.zip`.

- The data: GTFS, version 2026-10-20 (its own `feed_version`), valid 2023-08-15 to 2027-09-30 as a whole. Read on 2026-12-24 by `scripts/import_busway.py`.
- What is kept: the 12 lines of BusWay's own "Aveiro" timetable booklet. The twelve lines of BusWay's own 'Aveiro' timetable booklet (Linhas Intermunicipais e Inter-regionais). Checked against the data on 19 December 2026: they are exactly the BusWay lines with a stop in Aveiro; no other line in the file comes within 200 m of an Aveirobus stop.
- 689 trips, 23286 calls at 807 stops, 18 services, 90 route lines. Nothing is filled in or worked out: where a trip has a time in the data, the site has that time.
- Route lines are thinned from 272369 points to 25556 (a point within 2.5 m of the line between its neighbours is dropped). No stop and no time depends on them.
- The raw file is not in the repository; `data/source/busway/` holds what the import took from it.

### 7.1 Lines

| Line | Name in the data | Trips in the data | Stop orders | Stops | Day types on the site |
|---|---|---|---|---|---|
| 16 | Aveiro - Oliveira de Azeméis | 86 | 11 | 115 | Saturdays, Sundays and public holidays, Weekdays (except public holidays) |
| 17 | Aveiro - Vale de Cambra | 31 | 10 | 150 | Weekdays (except public holidays) |
| 18 | Aveiro - Figueira da Foz | 156 | 11 | 108 | Saturdays, Sundays and public holidays, Weekdays (except public holidays) |
| 19 | Aveiro - Cantanhede | 55 | 4 | 129 | Saturdays, Weekdays (except public holidays) |
| 20 | Aveiro - Praia de Mira | 23 | 7 | 115 | Weekdays (except public holidays) |
| 25 | Ovar - São Jacinto | 20 | 3 | 82 | Saturdays, Sundays and public holidays, Weekdays (except public holidays) |
| 32 | Sever do Vouga - Aveiro | 8 | 2 | 37 | Weekdays (except public holidays) |
| 33 | Aveiro - Ovar (p/ Válega) | 41 | 16 | 132 | Weekdays (except public holidays) |
| 34 | Aveiro - Ílhavo | 14 | 5 | 37 | Weekdays (except public holidays) |
| 35 | Aveiro - Praia da Barra | 34 | 4 | 24 | Saturdays, Sundays and public holidays, Weekdays (except public holidays) |
| 36 | Aveiro - Costa Nova | 207 | 11 | 68 | Saturdays, Sundays and public holidays, Weekdays (except public holidays) |
| 37 | Sever do Vouga - Aveiro | 14 | 6 | 145 | Weekdays (except public holidays) |

A direction of a BusWay line can have several stop orders (short workings, school trips, branches). The line page shows one table per direction and day type that contains every order; a trip that does not call somewhere shows "–". Each direction is named after the two ends of its longest trip; the planner and the stop pages say where each trip itself ends. BusWay's own destination texts (`trip_headsign`) are abbreviations for the bus display ("P CIÊNCIA INOV", "G NZRÉ SECUN") and are not used.

### 7.2 Stops shared with Aveirobus

BusWay and Aveirobus buses use the same poles inside Aveiro, but each operator has its own list of stops. 126 of the 807 BusWay stops were made the same stop as an Aveirobus stop; the other 681 are stops of their own. The rule (`scripts/lib_busway.py`): two stops are the same when they lie within 35 m of each other and buses of both operators pass them in the same direction, so that the two sides of a road are never mixed up; up to 70 m when they also have the same name and the same side letter. Each stop is used once. `data/source/busway_stops.json` holds decisions taken by hand.

Of the 126 shared stops, 80 are within 10 m, 115 within 20 m. Farther apart than 20 m:

| BusWay stop | Aveirobus stop | Apart | Direction of travel |
|---|---|---|---|
| 109 - Sacobão B (10284) | 109 / Sacobão B | 38 m | same direction, 1° apart |
| Av. Dr. Lourenço Peixinho - CTT A (10212) | Av. Dr. Lourenço Peixinho - CTT A | 37 m | same direction, 2° apart |
| Viaduto de Esgueira B (10215) | Viaduto de Esgueira B | 33 m | same direction, 1° apart |
| Av. Dr. Mário Sacramento - Centro Saude B (11010) | Av. Dr. Mário Sacramento - Centro Saúde B | 26 m | same direction, 0° apart |
| 109 - Sacobão A (15027) | 109 / Sacobão A | 26 m | same direction, 0° apart |
| Benfeitas B (15313) | Benfeitas B | 25 m | same direction, 0° apart |
| Av. de Santa Joana B (10262) | Av. Santa Joana B | 25 m | same direction, 0° apart |
| Escola Jaime Maglhães Lima A (10255) | Escola Jaime Magalhães Lima A | 25 m | same direction, 5° apart |
| Av. Dr. Lourenço Peixinho - Oita B (10259) | Av. Dr. Lourenço Peixinho - Oita B | 23 m | same direction, 1° apart |
| Av. Dr. Lourenço Peixinho - Oita A (10211) | Av. Dr. Lourenço Peixinho - Oita A | 23 m | same direction, 1° apart |
| Av. da Oita B (10424) | Av. da Oita B | 21 m | same direction, 2° apart |

Shared stops that the two operators **name differently** (the site shows the Aveirobus name and, on the stop page, BusWay's):

- BusWay "Av. de Artur Ravarra" (15025) is Aveirobus "Conservatório B": 2 m apart, same direction.
- BusWay "Correguinha B" (10225) is Aveirobus "Correguinha": 14 m apart, same direction.
- BusWay "Esgueira - Luciano de Castro B" (10217) is Aveirobus "Esgueira - Luciano de Castro A": 9 m apart, same direction.
- BusWay "Esgueira - Luciano de Castro A" (10254) is Aveirobus "Esgueira - Luciano de Castro B": 8 m apart, same direction.
- BusWay "João Padeiro B" (10226) is Aveirobus "João Padeiro A": 8 m apart, same direction.
- BusWay "João Padeiro A" (10244) is Aveirobus "João Padeiro B": 4 m apart, same direction.
- BusWay "Monte Cacia B" (10224) is Aveirobus "Monte Cacia": 11 m apart, same direction.
- BusWay "Quinta do Picado A" (11087) is Aveirobus "Qtª do Picado": 10 m apart, same direction.
- BusWay "Quinta Simão B" (10220) is Aveirobus "Qtª do Simão": 12 m apart, same direction.
- BusWay "R. Nova de Santiago" (10204) is Aveirobus "R. Nova de Santiago B": 12 m apart, same direction.
- BusWay "Tanques Aradas" (11094) is Aveirobus "Tanques de Aradas A": 5 m apart, same direction.

In two places (João Padeiro, Esgueira - Luciano de Castro) the operators use the letters A and B the other way round: the BusWay stop on one side of the road is the Aveirobus stop on that same side, with the other letter.

BusWay stops **left on their own** although an Aveirobus stop is within 60 m:

| BusWay stop | Nearest Aveirobus stop | Apart | Why not the same |
|---|---|---|---|
| Antiga Casa do Povo B (11090) | Antiga Casa do Povo | 13 m | other direction of travel |
| Cais de S. Jacinto (ferry) (10134) | S. Jacinto | 58 m | other direction of travel |
| Correguinha A (10245) | Correguinha | 9 m | other direction of travel |
| Correio de Aradas B (11015) | Correio de Aradas | 12 m | other direction of travel |
| Escola das Leirinhas B (11017) | Escola das Leirinhas | 11 m | other direction of travel |
| Estação da Luz B (17426) | Estação da Luz | 50 m | other direction of travel |
| Forte da Barra - Ferry (10311) | Forte da Barra | 43 m | other direction of travel |
| Monte Cacia A (10246) | Monte Cacia | 30 m | other direction of travel |
| R. Direita 1 B (17428) | R. Direita 1 | 28 m | other direction of travel |
| R. Direita 2 B (17427) | R. Direita 2 | 20 m | other direction of travel |
| R.Direita /R. do Abreu B (11016) | R. Direita / R. do Abreu | 28 m | other direction of travel |
| Terminal Rodoviário Aveiro (10285) | Terminal Rodoviário de Aveiro (Cais 2) | 13 m | set apart by hand |

Most of these are the other side of the road at a place where Aveirobus stops on one side only; they are filed under the same stop pair, so the stop page shows both.

By hand: Terminal Rodoviário Aveiro (10285) stays a stop of its own. BusWay's data has one stop for the whole bus terminal. Aveirobus has one stop for each quay it uses (Cais 1, Cais 2). Which quay a BusWay bus leaves from is not in BusWay's data, so its terminal stop is not merged into either quay: it stays a stop of its own, 13 m and 19 m from them.

Other names, added by hand so that people find the stop by the name of the place. They are shown under the stop's name and searched; BusWay's stop list itself has no town or place for a stop, only a street.

- **Largo Arrais Ançã** (10317): also "Costa Nova". BusWay's timetable booklet for Aveiro (in force 29 January 2026) prints this stop as "Largo Arrais Ançã - Costa Nova" on lines 35 and 36, and calls line 36 "Aveiro - Costa Nova". Words that find it without being shown: beach, praia, playa, plage, spiaggia, Strand.
- **Farol** (10299): also "Praia da Barra". BusWay's timetable booklet for Aveiro (in force 29 January 2026) prints this stop as "Farol - Praia da Barra" on line 35, and calls line 35 "Aveiro - Praia da Barra". Farol is Portuguese for lighthouse. Words that find it without being shown: beach, playa, plage, spiaggia, Strand, lighthouse, faro, phare, Leuchtturm.

### 7.3 Days

BusWay's services become three day types, the columns of its timetable booklet: weekdays except public holidays, Saturdays, Sundays and public holidays. A service that runs on several of them is entered once under each. The season codes of the booklet's legend become footnotes: PE = Período escolar; FE = Período não escolar; C = De setembro a junho; D = Apenas em julho e agosto; E = Apenas de junho a setembro; EA = Exceto agosto. A = all year.

| Service in the data | Days (Mon to Sun) | From | To | Dates removed | On the site |
|---|---|---|---|---|---|
| A_3 | 0100000 | 2026-09-01 | 2027-08-31 | 4 | BW.A_3.WD |
| A_DF | 0000001 | 2026-09-01 | 2027-08-31 | 1 | BW.A_DF.SUN_S1, BW.A_DF.SUN_S2, BW.A_DF.SUN_S3 |
| A_DU | 1111100 | 2026-09-01 | 2027-08-31 | 10 | BW.A_DU.WD |
| A_DUS | 1111110 | 2026-09-01 | 2027-08-31 | 10 | BW.A_DUS.SAT, BW.A_DUS.SAT_S1, BW.A_DUS.WD |
| A_DUSDF | 1111111 | 2026-09-01 | 2027-08-31 | 11 | BW.A_DUSDF.SAT, BW.A_DUSDF.SUN_S1, BW.A_DUSDF.SUN_S2, BW.A_DUSDF.SUN_S3, BW.A_DUSDF.WD |
| A_S | 0000010 | 2026-09-01 | 2027-08-31 | 0 | BW.A_S.SAT, BW.A_S.SAT_S1 |
| A_SDF | 0000011 | 2026-09-01 | 2027-08-31 | 1 | BW.A_SDF.SAT, BW.A_SDF.SUN_S1, BW.A_SDF.SUN_S2, BW.A_SDF.SUN_S3 |
| C_DU | 1111100 | 2026-09-01 | 2027-06-30 | 10 | BW.C_DU.WD |
| D_DUSDF | 1111111 | 2026-07-01 | 2026-08-31 | 7 | BW.D_DUSDF.SAT, BW.D_DUSDF.SUN, BW.D_DUSDF.WD |
| EA_DU | 1111100 | 2026-09-01 | 2027-07-31 | 10 | BW.EA_DU.WD |
| F20261101 | 0000001 | 2026-11-01 | 2026-11-01 | 0 | not used: a one-day timetable before the site's data starts |
| F20261111 | 0010000 | 2026-11-11 | 2026-11-11 | 0 | not used: a one-day timetable before the site's data starts |
| F20261201 | 0100000 | 2026-12-01 | 2026-12-01 | 0 | BW.F20261201.WD |
| F20261208 | 0100000 | 2026-12-08 | 2026-12-08 | 0 | BW.F20261208.WD |
| F20261225 | 0000100 | 2026-12-25 | 2026-12-25 | 0 | BW.F20261225.WD |
| FE_DU | 1111100 | 2026-12-19 | 2027-01-03 | 1 | BW.FE_DU.WD |
| PE_3 | 0100000 | 2026-01-05 | 2026-12-18 | 18 | BW.PE_3.WD |
| PE_DU | 1111100 | 2026-01-05 | 2026-12-18 | 81 | BW.PE_DU.WD |

**Public holidays.** The booklet runs the column "Domingos e Feriados" on public holidays, and the data does the same: it has a one-day service for each holiday it covers (2026-11-01, 2026-12-01, 2026-12-08, 2026-12-25), and on each line that service is exactly the Sunday timetable (`scripts/validate.py`, check 15). For the national public holidays inside the site's dates that the data has no entry for, the site applies the same rule: the Sunday and public-holiday services run, weekday and Saturday services do not. Those days: 2027-01-01 (Ano Novo), 2027-03-26 (Sexta-feira Santa), 2027-05-01 (Dia do Trabalhador), 2027-05-27 (Corpo de Deus), 2027-06-10 (Dia de Portugal). Aveiro's municipal holiday (12 May) is not treated as a BusWay holiday: BusWay is a regional operator and its data says nothing about it.

**School period.** The services of the school period (PE) and of the school holidays (FE) have dates in the data until 2027-01-03 only.
School-period trips also run from 2027-01-04 to 2027-02-05, in `data/source/calendar.json` under `busway_school_periods`. Source: BusWay notice 'Férias escolares: 16 dez a 3/jan' (published 11 December 2026, read 24 December 2026): on Monday 4 January the 'Período Escolar' timetables return on the whole network. End: the official school calendar 2026/2027 has the Carnival break on 8, 9 and 10 February 2027 (https://busway-cira.pt/avisos/2026/ferias-escolares-16-dez-a-3-jan/).
BusWay's file was downloaded again on 24 December 2026: it is still version 20 October 2026, identical to the one imported on 19 December. In it, the school-period trips did not run on 16 to 18 February 2026 (Carnival) and from 30 March to 10 April 2026 (Easter).
After 2027-02-05 the site still shows the all-year trips and says, on trip plans and stop pages, that school-period buses may be missing. Download the current file and run `scripts/import_busway.py` before then.

**Days changed by a notice.** BusWay notice 'Horários Natal/Ano Novo' (Natal_2026_A_A4_V4.pdf), page updated 16 December 2026, read 23 December 2026. Listed in `data/source/calendar.json` under `busway_special_days`. The line timetables still list every trip of a normal day; the trip planner and the stop pages show these days as announced:

- 2026-12-24: 43 trips (without the notice: 169). Line 16: 4, Line 18: 10, Line 19: 6, Line 25: 1, Line 36: 22.
- 2026-12-25: 23 trips (without the notice: 48). Line 18: 8, Line 36: 15.
- 2026-12-31: 43 trips (without the notice: 169). Line 16: 4, Line 18: 10, Line 19: 6, Line 25: 1, Line 36: 22.
- 2027-01-01: 23 trips (without the notice: 48). Line 18: 8, Line 36: 15.

Points to know:

- Line 25, Ovar to São Jacinto, 18:25: the notice says that the last departures are at about 18:00 and does not name this line, so the trip is not shown on 24 and 31 December. The 07:05 from São Jacinto is shown.
- Line 18 on 25 December and 1 January: the notice prints some times that differ from BusWay's data. Ílhavo (Câmara Municipal): 09:50, 12:55, 14:55, 16:55 and 17:55 towards Vagos (data: 09:54, 12:50, 14:54, 16:54, 17:54) and 10:20, 14:10 and 15:20 towards Aveiro (data: 10:24, 14:18, 15:24); arrival in Aveiro 10:55, 14:45 and 15:55 (data: 10:45, 14:35, 15:45). The site shows the data's times and the alert says that they can differ by up to 10 minutes.
- Line 36 on 25 December and 1 January: the 12:20 from Costa Nova does not call at the João Afonso school according to the notice (R. Clube dos Galitos 13:03, bus station 13:10), while in the data it does. The alert says so.

### 7.4 Things to know

- **Times are indicative.** BusWay's booklet (Mod. BusWay_Horarios_Aveiro_IR_IM, in force 2026-01-29) says: "Tempos de passagem meramente indicativos e não vinculativos". The line pages say so.
- **The data is newer than the booklet** (version 2026-10-20 against 2026-01-29). The site follows the data; the booklet was used to choose the lines and to read the legend.
- **Line 35 has no trip inside the site's dates**: all its services ended before 2026-12-01 (a summer line). Its page shows the timetable the data has, with the season as a footnote; the planner does not use it.
- **No live positions.** The live feed the site reads is Aveirobus's. BusWay buses are shown by timetable only, and the pages say so.
- **Fares in the data.** The file also has fares (`fare_attributes.txt`: ten prices from 1,50 € to 5,00 €, by pairs of stops). They do not agree with BusWay's fare table of 1 July 2026, which prints one on-board fare of 2,00 €. The site uses the fare table only (section 8).
- **Stops more than 25 m from the route line** of a BusWay line that calls there (the stop is drawn where the stop list puts it): Terminal Rodoviário Aveiro, 66 m (line 35, 36); Terminal Rodoviário Aveiro, 49 m (line 20); Terminal Rodoviário Aveiro, 48 m (line 18, 34); Terminal Rodoviário Aveiro, 44 m (line 17); Sever do Vouga - Central de Camionagem, 41 m (line 17); Escola Padre Donaciano, 41 m (line 33); 109 / Sacobão B, 39 m (line 18, 34); Terminal Rodoviário Aveiro, 39 m (line 19); Av. Dr. Lourenço Peixinho - CTT A, 37 m (line 16, 17, 18, 19, 20, 33, 34, 35, 36, 37); Viaduto de Esgueira B, 32 m (line 16, 17, 33, 37); Av. Dr. Mário Sacramento - Centro Saúde B, 28 m (line 19); S. Sebastião, 28 m (line 33); Escola Jaime Magalhães Lima A, 27 m (line 16, 17, 33, 37); 109 / Sacobão A, 27 m (line 18, 34); PRACETA QUINTA DA BOA HORA, 27 m (line 20); R. Nova de Santiago B, 27 m (line 33); Av. Santa Joana B, 26 m (line 16, 17, 18, 33, 34); Benfeitas B, 26 m (line 37).

## 8. Fares

Copied by hand into `data/source/fares.json` from the two operators' fare tables, and read against them twice:

- **Aveirobus**: "Gama Tarifária", Em vigor a partir de 1 de novembro de 2026 (`Gama Tarifária - Aveirobus.pdf`, https://www.aveirobus.pt/gama-tarifaria). 17 products copied, checked on 2026-12-19.
- **BusWay**: "Tarifas 2026", Entrada em vigor: 1 de julho de 2026 (`BusWay_Tarifas_2026_v9.pdf`, https://busway-cira.pt/tarifas/). 17 products copied, checked on 2026-12-24.

What the site does with them: the Fares page shows the tables; under a planned trip, the fare box adds up the tickets bought from the driver, says which Aveirobus zone a pre-bought ticket or a pass needs (Zone 2 when the ride starts or ends at a Zone 2 stop, Zone 1 otherwise), and names the combined ticket for BusWay line 36 with the ferry. Nothing else is worked out.

What the tables do not say, and the site therefore does not say either:

- Whether one Aveirobus ticket covers a change of bus. The table says the driver's ticket is "válido para uma viagem em qualquer percurso da rede". The fare box counts one ticket for each bus and says why.
- A fare for children under 4 on Aveirobus, or under 5 on BusWay.
- That a Zone 2 return or 10-trip ticket is valid on the whole city network. The table says it of the monthly pass ("Se escolher a zona 2 pode viajar em toda a rede urbana") and prices those tickets by zone without saying more. The site reads the tickets the same way as the pass, and says so on the Fares page.
- Whether the reduced return ticket for line 36 with the ferry is for residents only: BusWay's table says so, the Aveirobus table does not. The fare box quotes BusWay's wording.

Left out on purpose:

- Left out on purpose: the vehicle fares of the ferry (TRANSPORTE DE VEÍCULOS), linked instead; the conditions of the Passe Intermodal, Passe de Antigo Combatente and Passe Circula PT, named on the Fares page with a link to the table.

The combined pass (since version 0.11.0): Printed in BusWay's tables of 2026 and 2027: Intermodal, 'permite viajar em toda a Rede BusWay Região de Aveiro e Aveirobus', and 5,00 € to add it to the passes Geral, Social, Sub 18+TP and Sub 23+TP. Neither table says whether the ferry is included. Aveirobus's own table describes only the add-on for Transdev passes, without a price.

BusWay 2027: BusWay_Tarifas_2027_short_v4.pdf, in force from 1 January 2027: read on 24 December 2026, every price is the same. On that date make it the main document and remove 'next'.

Where to buy (`data/sales.json`, copied from the operators' pages on 24 December 2026): the opening hours of the bus station and its ticket offices, BusWay's agents in Aveiro and Ílhavo, and the 67 shops that load Aveirobus passes. Two entries look odd on the operator's own page and are shown as printed: "Carlos Reis" has a postcode of Oliveira do Bairro, and "iMake" and "LUCKY FINE" share one address.

The traveller's age, asked in the fare box for the reduced fares, is kept in the page's memory only. It is not stored on the device and is gone when the page is reloaded.

## 9. Wheelchair access

From `data/source/accessibility.json`. Neither operator's GTFS file has any accessibility field.

- **AVEIROBUS: confirmed.** All Aveirobus buses are wheelchair accessible. The São Jacinto ferry and its piers are accessible. Help with boarding is always given: some buses have an automatic ramp, used after telling the driver; on others the driver puts a manual ramp in place. There are no reduced fares of the operator's own for people with disabilities or their companions. (Câmara Municipal de Aveiro, mobility and transport division, by email, 2026-12-22.)
- **BUSWAY: not confirmed.** No official answer yet. Many of the buses are coaches, which can be very hard to board, so the site warns people to ask first. (asked, answer pending, 2026-12-22.)
- **Stops.** There is no list of stops with a raised kerb, bench or tactile paving. The Câmara only distinguishes stops with and without a shelter; that list has not been received.

