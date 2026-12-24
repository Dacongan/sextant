# Comprobado frente al NIST

Los tests comparan los resultados con el [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), que es público. Cada valor sale de la consulta enlazada en su fila (24 de diciembre de 2026):

| Propiedad | Estado | NIST | Sextant | Error relativo | URL |
|---|---|---|---|---|---|
| Agua: h | 10 bar, 300 °C | 3051.6324 kJ/kg | 3051.6324 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: T de saturación | 10 bar | 179.87801 °C | 179.87801 °C | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: P de saturación | 100 °C | 101.41800 kPa | 101.41800 kPa | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Agua: h | 50 bar, 20 °C | 88.606939 kJ/kg | 88.606939 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| R134a: h del vapor saturado | −10 °C, referencia ASHRAE | 244.52054 kJ/kg | 244.52087 kJ/kg | 0.00013 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, gas ideal: h | 300 K, 100 Pa | 311.41709 kJ/kg | 311.41731 kJ/kg | 0.00007 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, gas ideal: h | 1000 K, 100 Pa | 1075.6541 kJ/kg | 1075.6541 kJ/kg | < 0.00001 % | [consulta](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |

- Las coincidencias casi exactas son las esperadas: CoolProp y el NIST usan las mismas formulaciones de referencia (IAPWS-95 para el agua), así que la tabla comprueba que Sextant usa bien CoolProp (unidades, referencias, entradas), no la física.
- El NIST WebBook no incluye el aire ni el aire húmedo. El gas ideal se comprueba con N₂, comparando `gas_ideal` con el gas real del NIST a 100 Pa, donde los dos coinciden; el aire usa el modelo de CoolProp.
- La psicrometría se comprueba con balances de masa y energía en los tests.
- En los refrigerantes, la entalpía depende del estado de referencia: al NIST se le pide el mismo que usa Sextant, ASHRAE.
