# Data report

Generated 2026-12-05 by `scripts/make_report.py`. It lists every correction made while reading the official timetables, every cell that could not be read with certainty, every stop placed by an approximation rule, and everything that did not match.

Source of truth: the Aveirobus timetable PDFs for lines, stop order, times, day types and validity dates; `official_stop_names.txt` for spellings; OpenStreetMap only for positions and road shapes.

## Lines on the site

| Line | PDF | Read from | Valid from (as printed) | Directions | Stops | Tables | Columns | Trips in GTFS | Uncertain cells |
|---|---|---|---|---|---|---|---|---|---|
| 1 | aveirobus_media_6.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 89 | 4 | 36 | 36 | 0 |
| 2 | aveirobus_media_7.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 80 | 4 | 41 | 41 | 0 |
| 3 | aveirobus_media_8.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 100 | 4 | 33 | 39 | 0 |
| 4 | aveirobus_media_9.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 124 | 4 | 53 | 53 | 0 |
| 5 | aveirobus_media_10.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 55 | 4 | 32 | 32 | 0 |
| 6 | aveirobus_media_11.pdf | image (OCR + visual check) | 2025-06-01 | 2 | 77 | 4 | 28 | 28 | 0 |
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

548 stops in total: 427 found in OpenStreetMap by name, 45 taken from an OpenStreetMap stop point by order (3.1), 0 set by hand, 74 placed by an approximation rule (3.2), 2 without a position.

Everything in 3.1 and 3.2 is drawn on the map with a dashed outline, marked on the stop page, and listed in `tools/place-stops.html`, where each one can be confirmed or moved by tapping the map.

### 3.1 Taken from an OpenStreetMap stop point by order, not by name

OpenStreetMap has a stop point on the route, on the correct side of the road and in the right place between its neighbours, but with no name or a different name. The point is real; which timetable stop it is was worked out from the stop order, the printed times, the street names and the stop across the road. Please check these first.

| Stop | Lines | How it was identified |
|---|---|---|
| Arrocheira A | 1 | OSM stop point node/5396335647, on the route between R. das Flores A and Escola de Mataduços A and part of this line's OSM route; its OSM name is "Arrocheiras" |
| Arrocheira B | 1 | OSM stop point node/5396335648, on the route between Escola de Mataduços B and R. das Flores B and part of this line's OSM route; its OSM name is "Arrocheiras" |
| Av. Adelino Amaro da Costa A | 6, Azul | OSM stop point node/5394204040, on the route between Forca - Túnel A and Terminal Rodoviário de Aveiro (Cais 2); its OSM name is "Forca - Loja do Cidadão" |
| Av. Adelino Amaro da Costa B | 6, Verde | OSM stop point node/5394204039, on the route between Terminal Rodoviário de Aveiro (Cais 2) and Forca - Túnel B; its OSM name is "Forca - Loja do Cidadão" |
| Av. Dr. Mário Sacramento - Centro Saúde A | 10, 2, 7, 8 | OSM stop point node/1362965517, on the route between R. Dr. Mário Sacramento A and Av. da Oita A; its OSM name is "Rua Doutor Mário Sacramento - Centro de Saúde A" |
| Av. Dr. Mário Sacramento - Centro Saúde B | 10, 2, 7, 8 | OSM stop point node/1362965504, on the route between Av. da Oita B and R. Dr. Mário Sacramento B; its OSM name is "Rua Doutor Mário Sacramento - Centro de Saúde B" |
| Caçadores 10 - Misericórdia | 1, 10, 2, 3, 4, 5, 6, 7, 8 | OSM stop point node/2808808538, on the route between Av. Dr. Lourenço Peixinho - Capitania B and Av. 25 de Abril - Escola José Estevão B; its OSM name is "Rua Caçadores 10 - Misericórdia" |
| Caçadores 10 - Sé | 1, 10, 2, 3, 4, 5, 6, 7, 8 | OSM stop point node/2834104313, on the route between Av. Santa Joana A and Av. Dr. Lourenço Peixinho - Capitania A; its OSM name is "R. Caçadores 10 - Sé" |
| Capela da Alumieira A | 1 | OSM stop point node/2906200959, on the route between R. das Flores A and Escola de Mataduços A and part of this line's OSM route; its OSM name is "Capela d'Alumieira" |
| Capela da Alumieira B | 1 | OSM stop point node/4873436918, on the route between Escola de Mataduços B and R. das Flores B and part of this line's OSM route; its OSM name is "Capela d'Alumieira" |
| Conservatório B | 1, 11, 2, 3, 4, 5, 6, Verde | OSM stop point node/12463934474, on the route between Av. Santa Joana B and Hospital / Universidade A; its OSM name is "Baixa Santo António" |
| EB23 S. Bernardo A | 7 | OSM stop point node/5403434425, on the route between Santa Eufémia A and R. do Brejo A; its OSM name is "Ernesto Paiva" |
| EB23 S. Bernardo B | 7 | OSM stop point node/1699734128, on the route between R. do Brejo B and Santa Eufémia B; its OSM name is "EB 23 S. Bernardo" |
| Eixo - Praça J. Magalhães Lima A | 4 | OSM stop point node/5402264478, on the route between Igreja de Eixo A and R. do Forno; its OSM name is "Praça J. Magalhães Lima A" |
| Eixo - Praça J. Magalhães Lima B | 4 | OSM stop point node/5402264477, on the route between Eixo - Praça J. Magalhães Lima A and Igreja de Eixo B; its OSM name is "Praça J. Magalhães Lima B" |
| Escola da Vera Cruz | Azul | OSM stop point node/14294137870, on the route between R. António Rocha Madaíl A and R. Clube dos Galitos A and part of this line's OSM route; its OSM name is empty |
| Escolas de Nariz | 10, 12 | OSM stop point node/4874315941, on the route between Largo do Cruzeiro and Rotunda do Canto da Leira and part of this line's OSM route; its OSM name is empty |
| Forca - Hospital A | Azul | OSM stop point node/14294036640, on the route between Forca - Túnel A and Terminal Rodoviário de Aveiro (Cais 2) and part of this line's OSM route; its OSM name is empty |
| Forca - Hospital B | Verde | OSM stop point node/14294036639, on the route between Terminal Rodoviário de Aveiro (Cais 2) and Forca - Túnel B and part of this line's OSM route; its OSM name is empty |
| Forum | 1, 10, 2, 3, 4, 5, 6, 7, 8 | OSM stop point node/2541193609, on the route between Av. Santa Joana A and Av. Dr. Lourenço Peixinho - Capitania A and part of this line's OSM route; its OSM name is "R. Caçadores 10 - Misericórdia" |
| Loja do Cidadão A | Azul | OSM stop point node/14294036672, on the route between Forca - Túnel A and Terminal Rodoviário de Aveiro (Cais 2) and part of this line's OSM route; its OSM name is empty |
| Loja do Cidadão B | Verde | OSM stop point node/14294036671, on the route between Terminal Rodoviário de Aveiro (Cais 2) and Forca - Túnel B and part of this line's OSM route; its OSM name is empty |
| Parque da Cidade B | Verde | OSM stop point node/1699728724, on the route between Av. de Araújo e Silva B and Conservatório B; its OSM name is "Av. Araújo Silva / R. Castro Matoso" |
| R. de Ovar - Urbanização Santiago | 1, 3, 4, 5, 6 | OSM stop point node/1364747314, on the route between Eucalipto A and Mercado de Santiago and part of this line's OSM route; its OSM name is "R. de Ovar" |
| R. do Padrão A | 3 | OSM stop point node/5398472063, on the route between João Padeiro A and Largo Manuel Mateus Ventura A and part of this line's OSM route; its OSM name is "Escola Quinta do Loureiro" |
| R. do Padrão B | 3 | OSM stop point node/5398472062, on the route between R. da Liberdade / R. da Paz B and João Padeiro B and part of this line's OSM route; its OSM name is "Escola Quinta do Loureiro" |
| R. do Rossio | 10, 12 | OSM stop point node/4874315940, on the route between Largo do Cruzeiro and Rotunda do Canto da Leira and part of this line's OSM route; its OSM name is empty |
| R. dos Campinhos Sul A | 6 | OSM stop point node/5395534125, on the route between Campinhos Misericórdia A and R. dos Campinhos Norte A and part of this line's OSM route; its OSM name is "R. dos Campinho Sul" |
| R. dos Campinhos Sul B | 6 | OSM stop point node/5395534164, on the route between R. dos Campinhos Norte B and Campinhos Misericórdia B and part of this line's OSM route; its OSM name is "R. dos Campinho Sul" |
| R Eng. Silvestre Cunha | 10, 12 | OSM stop point node/4874315938, on the route between Largo do Cruzeiro and Rotunda do Canto da Leira; its OSM name is empty |
| R. J. F. Antiga Casal A | 3 | OSM stop point node/5398378873, on the route between Zona Industrial 1 A and Hipermercados 1 A and part of this line's OSM route; its OSM name is "R. João Francisco do Casal - Antiga Casal" |
| R. J. F. Antiga Casal B | 3 | OSM stop point node/5398378872, on the route between Hipermercados 1 B and Zona Industrial 1 B and part of this line's OSM route; its OSM name is "R. João Francisco do Casal - Antiga Casal" |
| R. J. F. Casal 1 A | 3 | OSM stop point node/5398378870, on the route between Zona Industrial 1 A and Hipermercados 1 A and part of this line's OSM route; its OSM name is "R. João Francisco do Casal" |
| R. J. F. Casal 1 B | 3 | OSM stop point node/5398378871, on the route between Hipermercados 1 B and Zona Industrial 1 B and part of this line's OSM route; its OSM name is "R. João Francisco do Casal" |
| R. J. F. Casal - Bombas A | 3 | OSM stop point node/5398378876, on the route between Zona Industrial 1 A and Hipermercados 1 A and part of this line's OSM route; its OSM name is "R. João Francisco do Casal - Bombas" |
| R. J. F. Casal - Bombas B | 3 | OSM stop point node/5398378875, on the route between Hipermercados 1 B and Zona Industrial 1 B and part of this line's OSM route; its OSM name is "R. João Francisco do Casal - Bombas" |
| R. Luís de Camões B | 1, 2 | OSM stop point node/14284741368, on the route between Esgueira - Luciano de Castro B and Ponte das Agras B; its OSM name is empty |
| R. Molareira | 5 | OSM stop point node/5403333789, on the route between R. do Barreiro B and Colégio D. José I; its OSM name is "R. Moleira" |
| Rego da Venda A | 6 | OSM stop point node/5395534131, on the route between R. Conselheiro Arnaldo Vidal A and R. Maritona 1 A and part of this line's OSM route; its OSM name is "Pego da Venda" |
| Rego da Venda B | 6 | OSM stop point node/5395534178, on the route between R. Maritona 1 B and R. Conselheiro Arnaldo Vidal B and part of this line's OSM route; its OSM name is "Pego da Venda" |
| Sarrazola - R. da Cruz A | 1 | OSM stop point node/5396679235, on the route between R. Dr. Marques da Costa / R. da Cruz A and R. da Igreja A and part of this line's OSM route; its OSM name is "R. da Cruz" |
| Sarrazola - R. da Cruz B | 1 | OSM stop point node/5396679233, on the route between R. da Igreja B and R. Dr. Marques da Costa / R. da Cruz B and part of this line's OSM route; its OSM name is "R. da Cruz" |
| Segurança Social | Verde | OSM stop point node/14294137869, on the route between Av. Dr. Lourenço Peixinho - Capitania A and Bombeiros Novos and part of this line's OSM route; its OSM name is empty |
| Sra. das Febres A | Azul | OSM stop point node/13905936393, on the route between R. António Rocha Madaíl A and R. Clube dos Galitos A and part of this line's OSM route; its OSM name is empty |
| Sra. das Febres B | Verde | OSM stop point node/14294137868, on the route between Bombeiros Novos and R. António Rocha Madaíl B and part of this line's OSM route; its OSM name is empty |

### 3.2 Placed by an approximation rule

Rules: **opposite** = across the road from the other side of the same stop. **street** = the stop is named after a street, so it is placed where the route runs along that street. **timing** = placed along the route between its neighbours in proportion to the printed times. **interpolated** = evenly spaced between its neighbours (no printed times to go by). All are 7 m to the right of the road centre line in the direction of travel.

| Stop | Rule | Detail | Lines |
|---|---|---|---|
| Arco do Comércio | timing | placed along the route between Escola da Vera Cruz and R. Clube dos Galitos A in proportion to the printed times | Azul |
| Av. 5 de Outubro A | opposite | across the road from Av. 5 de Outubro B, which is itself approximate | 11 |
| Av. 5 de Outubro B | street | middle of the route's run along Av. 5 de Outubro (484 m) | 11 |
| Bica | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Bico da Gândara A | interpolated | evenly spaced along the route between EB23 Castro Matoso B and Junta de Freguesia de São Bernardo A | 8 |
| Bico da Gândara B | opposite | across the road from Bico da Gândara A, which is itself approximate | 8 |
| Bombeiros da Celulose | interpolated | evenly spaced along the route between João Padeiro A and Junta de Freguesia de Cacia | 2 |
| Cafelada 1 | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Cafelada 2 | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Cais da Fonte Nova A | street | on Cais da Fonte Nova, where the route runs along it (309 m); position along it from the printed times | Azul |
| Cais da Fonte Nova B | opposite | across the road from Cais da Fonte Nova A, which is itself approximate | Verde |
| Centro de Saúde A | timing | placed along the route between Av. de Araújo e Silva A and Forca - Túnel A in proportion to the printed times | Azul |
| Centro de Saúde B | opposite | across the road from Centro de Saúde A, which is itself approximate | Verde |
| Ciência Viva | timing | placed along the route between Conservatório B and R. Clube dos Galitos B in proportion to the printed times | Verde |
| Costa do Valado 1 A | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Costa do Valado 1 B | opposite | across the road from Costa do Valado 1 A, which is itself approximate | 8 |
| Costa do Valado 2 A | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Costa do Valado 2 B | opposite | across the road from Costa do Valado 2 A, which is itself approximate | 8 |
| Cruz Alta A | timing | placed along the route between EB23 Castro Matoso B and Junta de Freguesia de São Bernardo A in proportion to the printed times | 8 |
| Cruz Alta B | opposite | across the road from Cruz Alta A, which is itself approximate | 8 |
| Cruz. S. Bernardo A | interpolated | evenly spaced along the route between R. do Caseiro A and R. Dr. Mário Sacramento A | 8 |
| Cruz. S. Bernardo B | opposite | across the road from Cruz. S. Bernardo A, which is itself approximate | 8 |
| EB1 de Eixo | interpolated | evenly spaced along the route between Eixo - Praça J. Magalhães Lima A and R. do Forno | 4 |
| EB23 de Eixo | interpolated | evenly spaced along the route between Eixo - Praça J. Magalhães Lima A and R. do Forno | 4 |
| Escola EB23 de Aradas | timing | placed along the route between Escola Primária Bom Sucesso A and Largo Acácio Rosa A in proportion to the printed times | 10 |
| Escola nº1 - A | timing | placed along the route between Av. de Araújo e Silva A and Forca - Túnel A in proportion to the printed times | Azul |
| Escola nº1 - B | opposite | across the road from Escola nº1 - A, which is itself approximate | Verde |
| Estação da Luz | interpolated | evenly spaced along the route between Igreja Quintãs B and Igreja Quintãs A | 10 |
| Estação de Aveiro - Arlindo Vincente | timing | placed along the route between Av. Dr. Lourenço Peixinho - CTT A and Forca - Túnel A in proportion to the printed times | 6 |
| Igreja de S. Bernardo A | interpolated | evenly spaced along the route between Junta de Freguesia de São Bernardo A and Santa Eufémia A | 8 |
| Igreja de S. Bernardo B | opposite | across the road from Igreja de S. Bernardo A, which is itself approximate | 8 |
| Igreja Póvoa do Valado | timing | placed along the route between Gândara B and R. do Chaimite in proportion to the printed times | 8 |
| Largo do Rossio | interpolated | evenly spaced along the route between R Eng. Silvestre Cunha and R. do Rossio | 10, 12 |
| Mamodeiro Centro | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Navigator | interpolated | evenly spaced along the route between João Padeiro A and Junta de Freguesia de Cacia | 2 |
| Nossa Senhora de Fátima | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| Parque da Cidade A | opposite | across the road from Parque da Cidade B | Azul |
| Póvoa do Valado de Cima | interpolated | evenly spaced along the route between Gândara B and R. do Chaimite | 8 |
| Qtª. Cardadeiras | interpolated | evenly spaced along the route between R. de São Bartolomeu and Hipermercados 2 B | 3 |
| Qtª do Meu Sonho A | interpolated | evenly spaced along the route between Junta de Freguesia de São Bernardo A and Santa Eufémia A | 8 |
| Qtª do Meu Sonho B | opposite | across the road from Qtª do Meu Sonho A, which is itself approximate | 8 |
| R. Calouste Gulbenkian A | street | on R. Calouste Gulbenkian, where the route runs along it (357 m); position along it from the printed times | Azul |
| R. Calouste Gulbenkian B | opposite | across the road from R. Calouste Gulbenkian A, which is itself approximate | Verde |
| R. Cega A | street | middle of the route's run along R. Cega (1609 m) | 8 |
| R. Cega B | opposite | across the road from R. Cega A, which is itself approximate | 8 |
| R. Cega / Travessa do Marco A | street | middle of the route's run along R. Cega (1609 m) | 8 |
| R. Cega / Travessa do Marco B | opposite | across the road from R. Cega / Travessa do Marco A, which is itself approximate | 8 |
| R. da Arrôta | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| R. da Liberdade | street | middle of the route's run along R. da Liberdade (353 m) | 3 |
| R. de Aveiro | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| R. de José Rosas | timing | placed along the route between Igreja Quintãs B and Igreja Quintãs A in proportion to the printed times | 10 |
| R. Direita 1 | interpolated | evenly spaced along the route between Igreja Quintãs B and Igreja Quintãs A | 10 |
| R. Direita 2 | interpolated | evenly spaced along the route between Igreja Quintãs B and Igreja Quintãs A | 10 |
| R. Direita Póvoa do Valado | street | middle of the route's run along R. Direita Póvoa do Valado (2309 m) | 8 |
| R. Direita / R. dos Louros | street | middle of the route's run along R. Direita (787 m) | 10 |
| R. do Lameirão A | interpolated | evenly spaced along the route between Verba B and R. da Charca A | 10, 12 |
| R. do Lameirão B | opposite | across the road from R. do Lameirão A, which is itself approximate | 10, 12 |
| R. Dr. Marques da Costa | street | middle of the route's run along R. Dr. Marques da Costa (400 m) | 1 |
| R. Fontainhas / Serviços Urbanos CMA A | street | middle of the route's run along R. Fontainhas (672 m) | 3 |
| R. Fontainhas / Serviços Urbanos CMA B | opposite | across the road from R. Fontainhas / Serviços Urbanos CMA A, which is itself approximate | 3 |
| R. Luís de Camões A | opposite | across the road from R. Luís de Camões B | 1, 2 |
| R. Neves Amado A | street | on R. Neves Amado, where the route runs along it (156 m); position along it from the printed times | Azul |
| R. Neves Amado B | opposite | across the road from R. Neves Amado A, which is itself approximate | Verde |
| São Bento - Póvoa do Valado A | opposite | across the road from São Bento - Póvoa do Valado B, which is itself approximate | 8 |
| São Bento - Póvoa do Valado B | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| São Tomé A | interpolated | evenly spaced along the route between R. do Chaimite and Gândara A | 8 |
| São Tomé B | opposite | across the road from São Tomé A, which is itself approximate | 8 |
| Sarrazola - Largo S. Bartolomeu | timing | placed along the route between Lavadouros de Sarrazola A and R. Dr. Marques da Costa / R. da Cruz A in proportion to the printed times | 1 |
| Tanques de Aradas B | opposite | across the road from Tanques de Aradas A | 2 |
| Trav. do Chaimite | interpolated | evenly spaced along the route between Gândara B and R. do Chaimite | 8 |
| Travessa das Escolas / Canafa | interpolated | evenly spaced along the route between R. do Rossio and Escolas de Nariz | 10, 12 |
| Travessa Eucalipto | interpolated | evenly spaced along the route between Escolas de Santiago and Eucalipto A | 3 |
| Urbanização Nova de Cacia | interpolated | evenly spaced along the route between Campo de Futebol Estrela Azul and Vale Caseiro | 2 |
| Vessada 1 | interpolated | evenly spaced along the route between Vessada and Fonte da Vessada | 10, 12 |

No position at all (not shown on the map, not usable in the trip planner until placed):

- R. Direita do Carregal A
- R. Direita do Carregal B

### 3.3 OpenStreetMap stop points with a similar name nearby

Hints for checking the stops above. These points were not used, because the official stop list has the two names as separate stops or because the point is not on the line's route.

| Stop | OpenStreetMap point | Its name | Distance |
|---|---|---|---|
| Av. Dr. Mário Sacramento - Centro Saúde A | node/1362965504 | Rua Doutor Mário Sacramento - Centro de Saúde B | 52 m |
| Av. Dr. Mário Sacramento - Centro Saúde A | node/1362965506 | Rua Doutor Mário Sacramento | 281 m |
| Av. Dr. Mário Sacramento - Centro Saúde A | node/1362965512 | R. Dr. Mário Sacramento | 357 m |
| Av. Dr. Mário Sacramento - Centro Saúde B | node/1362965506 | Rua Doutor Mário Sacramento | 232 m |
| Av. Dr. Mário Sacramento - Centro Saúde B | node/1362965512 | R. Dr. Mário Sacramento | 308 m |
| Av. Dr. Mário Sacramento - Centro Saúde B | node/1362965517 | Rua Doutor Mário Sacramento - Centro de Saúde A | 52 m |
| Bombeiros da Celulose | node/5398020254 | R. Bombeiros da Celulose | 280 m |
| Bombeiros da Celulose | node/5398020255 | R. Bombeiros da Celulose | 351 m |
| Capela da Alumieira A | node/4873436918 | Capela d'Alumieira | 9 m |
| Capela da Alumieira B | node/2906200959 | Capela d'Alumieira | 9 m |
| Caçadores 10 - Misericórdia | node/2541193609 | R. Caçadores 10 - Misericórdia | 12 m |
| Caçadores 10 - Misericórdia | node/2834104313 | R. Caçadores 10 - Sé | 182 m |
| Caçadores 10 - Sé | node/2541193609 | R. Caçadores 10 - Misericórdia | 184 m |
| Caçadores 10 - Sé | node/2808808538 | Rua Caçadores 10 - Misericórdia | 182 m |
| Centro de Saúde A | node/1362965504 | Rua Doutor Mário Sacramento - Centro de Saúde B | 78 m |
| Centro de Saúde A | node/1362965517 | Rua Doutor Mário Sacramento - Centro de Saúde A | 43 m |
| Centro de Saúde B | node/1362965504 | Rua Doutor Mário Sacramento - Centro de Saúde B | 93 m |
| Centro de Saúde B | node/1362965517 | Rua Doutor Mário Sacramento - Centro de Saúde A | 48 m |
| Conservatório B | node/12559359154 | Conservatório | 20 m |
| EB23 S. Bernardo A | node/1699734128 | EB 23 S. Bernardo | 100 m |
| EB23 S. Bernardo A | node/1699734143 | Rotunda São Bernardo | 172 m |
| EB23 S. Bernardo A | node/1699734145 | Rotunda São Bernardo | 164 m |
| EB23 S. Bernardo B | node/1699734143 | Rotunda São Bernardo | 221 m |
| EB23 S. Bernardo B | node/1699734145 | Rotunda São Bernardo | 236 m |
| Eixo - Praça J. Magalhães Lima A | node/5402264477 | Praça J. Magalhães Lima B | 7 m |
| Eixo - Praça J. Magalhães Lima B | node/5402264478 | Praça J. Magalhães Lima A | 7 m |
| Escola da Vera Cruz | node/5409286719 | Escola Básica da Vera Cruz | 132 m |
| Estação de Aveiro - Arlindo Vincente | node/2711749211 | Estação - R. Arlindo Vicente | 265 m |
| Estação de Aveiro - Arlindo Vincente | node/4857573219 | Estação de Aveiro | 298 m |
| Igreja de S. Bernardo A | node/2906053934 | Junta Freguesia de São Bernardo | 399 m |
| Igreja de S. Bernardo B | node/2906053934 | Junta Freguesia de São Bernardo | 395 m |
| Loja do Cidadão A | node/5394204039 | Forca - Loja do Cidadão | 226 m |
| Loja do Cidadão A | node/5394204040 | Forca - Loja do Cidadão | 238 m |
| Loja do Cidadão B | node/5394204039 | Forca - Loja do Cidadão | 235 m |
| Loja do Cidadão B | node/5394204040 | Forca - Loja do Cidadão | 247 m |
| R. Dr. Marques da Costa | node/5396679238 | R. Dr. Marques da Costa / R. da Cruz | 214 m |
| R. Dr. Marques da Costa | node/5396679239 | R. Dr. Marques da Costa / R. da Cruz | 196 m |
| R. J. F. Antiga Casal A | node/5398378872 | R. João Francisco do Casal - Antiga Casal | 20 m |
| R. J. F. Antiga Casal B | node/5398378873 | R. João Francisco do Casal - Antiga Casal | 20 m |
| R. J. F. Casal - Bombas A | node/5398378875 | R. João Francisco do Casal - Bombas | 16 m |
| R. J. F. Casal - Bombas B | node/5398378876 | R. João Francisco do Casal - Bombas | 16 m |
| R. da Liberdade | node/5398472053 | R. da Liberdade / R. da Paz | 174 m |
| R. da Liberdade | node/5398472054 | R. da Liberdade / R. da Paz | 156 m |
| Sarrazola - Largo S. Bartolomeu | node/4873464185 | Largo São Bartolomeu | 183 m |
| Tanques de Aradas B | node/5405107639 | Tanques Aradas | 30 m |
| Travessa Eucalipto | node/5403604498 | Eucalipto | 163 m |
| Travessa Eucalipto | node/5403604501 | Eucalipto | 97 m |
| Urbanização Nova de Cacia | node/5398020248 | Urb. Nova de Cacia | 31 m |
| Urbanização Nova de Cacia | node/5398020249 | Urb. Nova de Cacia | 34 m |

## 4. Things that did not match

### 4.1 Stop names against the official list

- **Av. 5 de Outubro A**: the official list has "Av. 5 de Outubro" with no A/B. The timetable prints both sides, so the site keeps the letter.
- **Av. 5 de Outubro B**: the official list has "Av. 5 de Outubro" with no A/B. The timetable prints both sides, so the site keeps the letter.
- **Campo de Futebol Estrela Azul A**: the official list has "Campo de Futebol Estrela Azul" with no A/B. The timetable prints both sides, so the site keeps the letter.
- **Urbanização Nova de Cacia A**: the official list has "Urbanização Nova de Cacia" with no A/B. The timetable prints both sides, so the site keeps the letter.

### 4.2 A/B letters: OpenStreetMap against the timetable

The A/B letter on the site comes from the timetable and the direction of travel (the stop is on the right-hand side of the road), never from OpenStreetMap. For these stops the OpenStreetMap `ref` tag carries the other letter:

| Stop on the site | OpenStreetMap point | OSM ref |
|---|---|---|
| Av. Santa Joana B | node/1799579515 | A |
| R. Bombeiros Velhos A | node/1699814703 | B |
| R. Bombeiros Velhos B | node/5417734727 | A |
| R. D. João Evangelista Lima Vidal A | node/5395534156 | B |
| Pontão Nó Central B | node/1699826804 | A |
| Forca - Túnel B | node/5394204043 | A |
| Forca - Túnel A | node/5395534139 | B |
| Pontão Nó Central A | node/1699826778 | B |
| R. Conselheiro Arnaldo Vidal B | node/5395534180 | A |
| Alameda / Igreja A | node/5405381395 | B |
| Av. Adelino Amaro da Costa B | node/5394204039 | A |
| Av. Adelino Amaro da Costa A | node/5394204040 | B |

### 4.3 Stops with no printed time (times estimated, shown with ≈)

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
- Line 6 to Escolas Velhas Oliveirinha A: Mercado de Santiago, R. Nova de Santiago A, Av. da Universidade B, Conservatório A, Av. Santa Joana A, Forum, Av. Dr. Lourenço Peixinho - Oita A, Forca - Túnel A, Pontão Nó Central A, Guarda Fiscal / ISCIA B, Capela de São Geraldo B, Patela B, R. D. João Evangelista Lima Vidal B, R. de São Brás, Capela de S. Brás, R. dos Campinhos Norte B, R. dos Campinhos Sul B, Campinhos Misericórdia B, R. Anselmo Neto B, R. do Marco B, R. Maritona 2 B, R. Maritona 1 B, Rego da Venda B, R. Conselheiro Arnaldo Vidal B, R. Melões 1, R. Melões / Fonte, R. Melões / Granja de Cima, R. Picoto / Carrajoa, R. Picoto, Picoto / Urbanização, Largo da Feira A
- Line 7 to Colégio D. José I: Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, R. do Brejo B, Santa Eufémia B, Escola Areias de Vilar B, Areais B, R. Padre Américo B, Patela B, R. Forninhos 2 B, R. Forninhos 1 B, R. das Quintas B, R. da Qtª do Torto / R. Azenha da Moita B, Qtª do Torto / Chão do Além B, Qtª das Rosas B, Capela de S. Romão B, R. da Azenha 3 B
- Line 7 to Fonte de Esgueira: R. da Azenha / R. de S. João, R. da Azenha 3 A, Capela de S. Romão A, Qtª das Rosas A, Qtª do Torto / Chão do Além A, R. da Qtª do Torto / R. Azenha da Moita A, R. das Quintas A, R. Forninhos 1 A, R. Forninhos 2 A, Patela A, R. Padre Américo A, Areais A, Escola Areias de Vilar A, Santa Eufémia A, R. do Brejo A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 8 to Fonte de Esgueira: Póvoa do Valado de Cima, R. Direita Póvoa do Valado, Trav. do Chaimite, R. do Chaimite, Cafelada 1, Cafelada 2, Bica, R. de Aveiro, Nossa Senhora de Fátima, R. da Arrôta, São Tomé A, Costa do Valado 1 A, Costa do Valado 2 A, Gândara A, Bico da Gândara A, R. Cega / Travessa do Marco A, R. Cega A, Igreja de S. Bernardo A, Qtª do Meu Sonho A, Santa Eufémia A, R. do Caseiro A, Cruz. S. Bernardo A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 8 to São Bento - Póvoa do Valado B: Esgueira - Carramona, Esgueira - Luciano de Castro A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, Av. Dr. Mário Sacramento - Centro Saúde B, Cruz. S. Bernardo B, R. do Caseiro B, Santa Eufémia B, Qtª do Meu Sonho B, Igreja de S. Bernardo B, R. Cega B, R. Cega / Travessa do Marco B, Bico da Gândara B, Gândara B, Costa do Valado 2 B, Costa do Valado 1 B, São Tomé B, Póvoa do Valado de Cima, R. Direita Póvoa do Valado, Trav. do Chaimite, R. do Chaimite, Cafelada 1, Cafelada 2, Bica, R. de Aveiro, Nossa Senhora de Fátima, R. da Arrôta
- Line 10 to Fonte de Esgueira: R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, Largo da Capela de Verba, R. Direita de Verba, R. do Lameirão A, R. da Charca A, Estação da Luz, R. Direita 2, R. Direita 1, R. de Aveiro - Quintãs A, Fonte Velha A, R. Direita / R. da Estação A, Capela Qtª do Picado A, Escolas Qtª do Picado A, Qtª do Picado, R. Direita / R. do Beato A, Centro de Saúde Aradas A, Arquivo Distrital A, Escola Primária Bom Sucesso A, Largo Acácio Rosa A, Senhora das Dores A, Capitão Lebre / Júlio Catarino A, Botafogo A, 109 / Verdemilho A, 109 / Sacobão A, Av. Dr. Mário Sacramento - Centro Saúde A, Av. da Oita A, Forum, Av. Dr. Lourenço Peixinho - Oita A, R. de Viseu, Viaduto de Esgueira B, Escola Jaime Magalhães Lima B, Esgueira - Luciano de Castro B, Esgueira - Pelourinho
- Line 10 to Verba B: Esgueira - Carramona, Esgueira - Luciano de Castro A, Escola Jaime Magalhães Lima A, Viaduto de Esgueira A, Av. Dr. Lourenço Peixinho - Oita B, Av. da Oita B, Av. Dr. Mário Sacramento - Centro Saúde B, 109 / Sacobão B, 109 / Verdemilho B, Botafogo B, Capitão Lebre / Júlio Catarino B, Senhora das Dores B, Largo Acácio Rosa B, Escola Primária Bom Sucesso B, Arquivo Distrital B, Centro de Saúde Aradas B, R. Direita / R. do Beato B, R. Direita / R. dos Louros, Escolas Qtª do Picado B, Capela Qtª do Picado B, R. Direita / R. da Estação B, Fonte Velha B, R. de Aveiro - Quintãs B, Cabeço Quintãs B, R. do Lamarão B, R. da Charca B, Estação da Luz, R. Direita 2, R. Direita 1, R. do Lameirão B, R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, Largo da Capela de Verba, R. Direita de Verba
- Line 11 to Universidade - Crasto: Av. 5 de Outubro B, Av. Santa Joana B, Universidade - Antiga Reitoria A, Universidade - Pavilhão A
- Line 11 to Terminal Rodoviário de Aveiro (Cais 1): Universidade - Pavilhão B, Universidade - Antiga Reitoria B, Av. Santa Joana A, Av. 5 de Outubro A
- Line 12 to EB23 Castro Matoso B: R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, R. Direita de Verba, R. do Lameirão A, R. da Charca A, R. do Lamarão A, Cabeço Quintãs A, Alameda / Igreja A, R. Direita / R. do Sol A, Gândara B
- Line 12 to Verba B: Gândara A, R. Direita / R. do Sol B, Alameda / Igreja B, Cabeço Quintãs B, R. do Lamarão B, R. da Charca B, R. do Lameirão B, R. das Quintas / Verba, Largo do Cruzeiro, R Eng. Silvestre Cunha, Largo do Rossio, Travessa das Escolas / Canafa, Rotunda do Canto da Leira, Fonte de Costeira, Vessada - Bairro, Vessada 1, Vessada / Passagem de Nível, Verba / Póvoa do Valado, Antigas Escolas de Verba, R. Direita de Verba

Their times are interpolated between the printed times before and after, in proportion to distance along the route, and rounded down to the minute. In `stop_times.txt` they have `timepoint=0`.

### 4.4 Placement notes

- Esgueira - Luciano de Castro A: more than one OpenStreetMap point fits; used node/12587793311 (others: node/5398378851)
- ISCAUA A: more than one OpenStreetMap point fits; used node/4852045632 (others: node/1699814700)
- R. Nova de Santiago A: more than one OpenStreetMap point fits; used node/4857334678 (others: node/1699716531)
- Esgueira - Luciano de Castro B: more than one OpenStreetMap point fits; used node/5398378851 (others: node/12587793311, node/1482464016)
- R. Dr. Mário Sacramento B: more than one OpenStreetMap point fits; used node/1362965512 (others: node/1362965506)
- Capela de Aradas B: more than one OpenStreetMap point fits; used node/5403604505 (others: node/5403604506)
- João Padeiro B: more than one OpenStreetMap point fits; used node/12714709941 (others: node/3575233906)
- Escolas Velhas Oliveirinha A: more than one OpenStreetMap point fits; used node/5395534182 (others: node/5395534183)
- Patela A: more than one OpenStreetMap point fits; used node/5395534155 (others: node/3294339212)
- Patela B: more than one OpenStreetMap point fits; used node/5395534152 (others: node/5403414327)
- Av. 25 de Abril - Escola José Estevão A: more than one OpenStreetMap point fits; used node/5368271758 (others: node/1699892416)
- Gândara A: more than one OpenStreetMap point fits; used node/5405326920 (others: node/4874522244)
- EB23 Castro Matoso A: more than one OpenStreetMap point fits; used node/4874195966 (others: node/5405326919)
- Gândara B: more than one OpenStreetMap point fits; used node/4874522244 (others: node/5405326920)
- Verba B: more than one OpenStreetMap point fits; used node/5410259986 (others: node/5410259987)
- Igreja Quintãs B: more than one OpenStreetMap point fits; used node/5405381399 (others: node/5405381400)
- Igreja Quintãs A: more than one OpenStreetMap point fits; used node/5405381399 (others: node/5405381400)
- Line 4:0: not placed: R. Direita do Carregal A
- Line 4:1: not placed: R. Direita do Carregal B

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
- Towards Verba B the timetable has a row "Escola EB23 de Aradas" (two school-day trips) that the stop diagram for this direction does not show. It was added between Largo Acácio Rosa B and Escola Primária Bom Sucesso B, mirroring its place in the other direction, and is only served by the trips that print a time for it.
- Towards Verba B, trips that continue to Verba have dashes at R. de José Rosas and Igreja Quintãs A. The three stops printed between those two in the diagram (Estação da Luz, R. Direita 2, R. Direita 1) are left out of those trips; Cabeço Quintãs B, R. do Lamarão B, R. da Charca B and R. do Lameirão B are kept, because they lie on the only road between Quintãs and Verba. This is a deduction, not something the PDF states.
- Weekday table towards Verba B, 12th column: 20:33 at Verba A, then 20:50 at R. do Rossio (17 minutes; other trips take 5 or 6). Kept exactly as printed.

**Line 12**

- Read from an image-only PDF. Every time was read by two independent methods (OCR of each row, and a nearest-neighbour reader trained on this page's own digits) and then compared cell by cell with the image.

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
| WD_T | Dias úteis | Escolar 2.ª, 3.ª e 5.ª feira – realiza-se à 2.ª, 3.ª e 5.ª feira no período coincidente com o calendário escolar em vigor | 64 |
| WD_XAUG | Dias úteis (exceto agosto) |  | 166 |
| WE | Fim de semana e feriados |  | 86 |

Assumptions (all can be changed in `data/source/calendar.json`):

- Public holidays are Portugal's 13 mandatory national holidays plus Aveiro's municipal holiday, 12 May (Santa Joana). Carnival Tuesday is optional and is treated as a normal day. Holidays in the window: 2026-12-01 (Restauração da Independência), 2026-12-08 (Imaculada Conceição), 2026-12-25 (Natal), 2027-01-01 (Ano Novo), 2027-03-26 (Sexta-feira Santa), 2027-03-28 (Domingo de Páscoa), 2027-04-25 (Dia da Liberdade), 2027-05-01 (Dia do Trabalhador), 2027-05-12 (Feriado Municipal de Aveiro (Santa Joana)), 2027-05-27 (Corpo de Deus), 2027-06-10 (Dia de Portugal), 2027-08-15 (Assunção de Nossa Senhora).
- "Dias úteis" = Monday to Friday except those holidays. "Fim-de-semana e feriados" = Saturdays, Sundays and those holidays.
- "Domingos ou 2.ª feira se feriado" is read as: runs on Sunday, except when the Monday is a public holiday, in which case it runs on that Monday instead. No Monday in the current window is a holiday, so this reading changes nothing yet.
- School year 2026/2027 (Despacho n.º 8368/2024, de 25 de julho, alterado pelos Despachos n.º 9989/2025 e n.º 10430/2026): terms 2026-09-11 to 2026-12-15; 2027-01-04 to 2027-03-19; 2027-04-05 to 2027-06-11; breaks inside terms 2027-02-08 to 2027-02-10.
  - Classes started between 11 and 15 September 2026 (each school chose); 11 September is used. Secondary science-humanities courses started on 21 September 2026. Both dates are before the feed window, so they change nothing in the current data.
  - Classes end on 4 June 2027 (years 9, 11, 12), 11 June 2027 (years 5-8, 10) and 30 June 2027 (pre-school, years 1-4). 11 June is used for 'Escolar' trips.

