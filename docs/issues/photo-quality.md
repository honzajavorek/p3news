# Get better photos of politicians

Pictures of opinion pieces show the author in a circle, where the photo is 224 px wide. Only the photos of Nekola (230 px) and Valová (234 px) in `src/p3news/photos/` are that large, the other 27 out of 29 get enlarged and look soft.

The worst ones get enlarged more than twice:

| Photo | Width |
|---|---|
| Bartko | 52 px |
| Konrádová | 83 px |
| Málek | 89 px |
| Sedláčková | 100 px |
| Smužová, Dobiáš | 107 px |
| Pevná | 108 px |
| Dobeš | 110 px |
| Křeček | 111 px |

It's because programydovoleb.cz has photos of only 266×400 px (399×400 px for Valová and Rut) and `scripts/update_photos.py` crops them to the face. Ideas:

- Find out if programydovoleb.cz has larger originals. Honza knows the people behind it.
- Get larger photos elsewhere, e.g. from websites of the parties. The script overwrites photos of people who are on programydovoleb.cz, so it would have to skip these.
- Crop less tightly (`CROP_WIDTH` in `src/p3news/photos.py`). Photos would be sharper, but faces smaller. It doesn't help where the face already fills the original.

Six members have no photo at all, see [opinion pieces](opinion-pieces.md).
