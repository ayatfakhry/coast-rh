# Sources and attribution

- Raw SC02 RINEX: SOPAC public mirror, daily paths such as https://garner.ucsd.edu/pub/rinex/2021/015/sc020150.21d.Z . Headers identify UNAVCO archive origin and station DOI `10.7283/T5R20ZG6`. Data are fetched from the source rather than relabeled as project-owned observations.
- Precise GPS orbits: IGS final products mirrored by SOPAC, such as https://garner.ucsd.edu/pub/products/2140/igs21405.sp3.Z . All source URLs and SHA-256 checksums are in `data/manifest.json` after download.
- Measured tide reference: NOAA CO-OPS station 9449880, Friday Harbor, https://tidesandcurrents.noaa.gov/stationhome.html?id=9449880 . API https://api.tidesandcurrents.noaa.gov/api/prod/ . `water_level`, verified observations only, MSL datum, meters, UTC, six-minute sampling. Not tidal predictions.
- Published station strategy: https://gnssrefl.readthedocs.io/en/latest/use_cases/use_sc02.html . Elevation and azimuth masks and reflector-height range are taken from this worked case.
- Sampling/site design: https://gnssrefl.readthedocs.io/en/latest/pages/new_station.html . A 30-second sampling interval is not a universal exclusion rule; achievable reflector heights depend on geometry and wavelength.
- Format and timescale documentation: https://gnssrefl.readthedocs.io/en/latest/pages/file_structure.html . GPS time and SNR observable definitions.
- Established comparator: https://github.com/kristinemlarson/gnssrefl/ , installed version 4.3.1, GPL-3.0. Used as an optional validation dependency, not copied into this project's original source.

When showing outputs created using gnssrefl, cite: Larson, K.M. (2024), gnssrefl: an open source python software package for environmental GNSS interferometric reflectometry applications, GPS Solutions 28, 165. DOI: 10.1007/s10291-024-01694-8.

The method and site have a published history. See the Friday Harbor worked case for Larson, Ray and Williams (2017), and other original studies. This project is an engineering reproduction and validation, not a new sea-level measurement method.
