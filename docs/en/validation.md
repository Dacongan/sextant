# Checked against NIST

The tests compare the results with the [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/), which is public. Each value comes from the query linked in its row (24 December 2026):

| Property | State | NIST | Sextant | Relative error | URL |
|---|---|---|---|---|---|
| Water: h | 10 bar, 300 °C | 3051.6324 kJ/kg | 3051.6324 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: saturation T | 10 bar | 179.87801 °C | 179.87801 °C | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: saturation P | 100 °C | 101.41800 kPa | 101.41800 kPa | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| Water: h | 50 bar, 20 °C | 88.606939 kJ/kg | 88.606939 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| R134a: h of the saturated vapor | −10 °C, ASHRAE reference | 244.52054 kJ/kg | 244.52087 kJ/kg | 0.00013 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, ideal gas: h | 300 K, 100 Pa | 311.41709 kJ/kg | 311.41731 kJ/kg | 0.00007 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |
| N₂, ideal gas: h | 1000 K, 100 Pa | 1075.6541 kJ/kg | 1075.6541 kJ/kg | < 0.00001 % | [query](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm) |

- The nearly exact matches are expected: CoolProp and NIST use the same reference formulations (IAPWS-95 for water), so the table checks that Sextant uses CoolProp correctly (units, references, inputs), not the physics.
- The NIST WebBook does not include air or humid air. The ideal gas is checked with N₂, comparing `ideal_gas` with the NIST real gas at 100 Pa, where the two agree; air uses the CoolProp model.
- Psychrometrics is checked with mass and energy balances in the tests.
- For refrigerants, enthalpy depends on the reference state: NIST is asked for the same one Sextant uses, ASHRAE.
