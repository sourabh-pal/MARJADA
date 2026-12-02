# MARJADA — consolidated release

**Model-based Adaptive Reconstruction for Just-in-time Activation and Deactivation**

> **WORK IN PROGRESS**

MARJADA is a model-based tool for verifying the implementability and realisability 
of runtime configurations in dynamically adaptable systems.

The tool verifies whether the current dynamic configuration remains realisable after 
a runtime adaptation. Whenever a feature is activated or deactivated, MARJADA 
reconstructs the resulting configuration and verifies whether the adapted configuration 
satisfies the required realisability conditions.


## Start

Use Python 3 with Tkinter installed. No third-party Python packages are required,
And verify the installation:

```bash
python3 --version
```
Then clone this repository:

```bash
git clone <repository-url>
cd MARJADA
```

Open a terminal in the extracted MARJADA folder and run:

```bash
python3 main.py
```

On macOS the application uses Tk's native Aqua theme when available.

## Workflow

1. File > Open Feature Model: choose Example/teastore.txt, or your own model file.
2. Choose Invocation Features from active features, then Apply. The TeaStore
   examples use WebUI as an invocation feature.
3. Verify Configuration checks the current configuration without changing it.
4. Choose ADD or REMOVE, select one feature, and click Apply Adaptation.
5. Browse invocation paths first, select one or several, then Show.
   No returns to path selection; Yes confirms.
7. Show Model > Whole Feature Model / Barebone Model / Current Configuration
   > Apply opens a diagram.
   Barebone means the original initial set, not the current adapted state.


## Examples

* Example/teastore.txt: the supplied 22-feature TeaStore case.



## License

The original LICENSE file is included unchanged.
