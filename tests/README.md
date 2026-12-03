# Pruebas automatizadas

Desde la raíz: `python -B -m unittest discover -s tests -v`.

30 pruebas de rasterización, AABB e integridad; 9 de persistencia de récords. No requieren Pygame. Los datos de prueba de persistencia se aíslan en directorios temporales. Los resultados históricos y la regresión local se conservan en esta carpeta. Las pruebas no sustituyen la validación gráfica ni miden rendimiento. La medición de rendimiento corresponde a la versión previa a la corrección de récords.
