# Multimodal / mobile network references

This page records references specifically supporting the mobile / multimodal extension of the wildfire network.

## MULTI-2026-THREE-TIER

**Title:** An edge-intelligent three-tier framework for real-time forest fire detection, integrating WSNs, WMSNs, and UAVs  
**Venue:** Internet of Things, Vol. 36, 2026  
**DOI:** https://doi.org/10.1016/j.iot.2025.101861  
**Publisher page:** https://www.sciencedirect.com/science/article/pii/S2542660525003750

Why relevant:
- explicit three-tier architecture
- scalar WSN nodes for early detection
- smart sensor / multimedia verification
- UAV final confirmation
- real WSN testbed validation

## MULTI-2024-IOT-UAV

**Title:** Towards early forest fire detection and prevention using AI-powered drones and the IoT  
**Publisher page:** https://www.sciencedirect.com/science/article/pii/S2542660524001896

Why relevant:
- low-cost fire-detection IoT nodes
- LoRaWAN connectivity
- autonomous UAV visual verification
- integrated cloud monitoring
- demonstrates the “fixed detection -> UAV verification” pattern

## MULTI-2025-PROMETHEUS

**Title:** Project Prometheus  
**Repository / publication:** University of California eScholarship  
**URL:** https://escholarship.org/uc/item/589590hd

Why relevant:
- low-cost solar-powered LoRa sensor modules
- overhead UAV aggregates node data
- weather-station data integrated with sensing
- very close to the “UAV as data collector” concept

## MULTI-2025-UAV-LORA-GATEWAY

**Title:** Design and analysis of a LoRa-based system with scheduled transmissions from IoT nodes to UAV in rural areas  
**Venue:** Ad Hoc Networks 175 (2025), 103868  
**DOI:** https://doi.org/10.1016/j.adhoc.2025.103868  
**Publisher page:** https://www.sciencedirect.com/science/article/pii/S1570870525001167

Why relevant:
- terrestrial low-power nodes without Internet
- LoRa / LoRaWAN
- gateway mounted onboard UAV
- scheduled communications during UAV passes

## MULTI-2026-ZIGBEE-LORA

**Title:** A hybrid Zigbee-LoRa sensor network with integrated machine learning for ignition-stage wildfire risk monitoring  
**Venue:** Frontiers in Communications and Networks, 2026  
**DOI:** https://doi.org/10.3389/frcmn.2026.1783392  
**URL:** https://www.frontiersin.org/journals/communications-and-networks/articles/10.3389/frcmn.2026.1783392/full

Why relevant:
- local mesh + long-range LoRa hierarchy
- gateway architecture
- deployable wildfire monitoring testbed

## MULTI-2026-UAV-UGV-SN

**Title:** Intelligent UAV-UGV-SN Systems for Monitoring and Avoiding Wildfires in Context of Sustainable Development of Smart Regions  
**Venue:** Sustainability, 2026  
**DOI:** https://doi.org/10.3390/su18083908

Why relevant:
- integrates UAVs, UGVs and stationary sensor networks
- heterogeneous telemetry fusion
- deployment / infrastructure placement methodology

## MULTI-2025-LORAWAN-FOREST

**Title:** Addressing Decentralized LoRaWAN-Based Wildfire Monitoring in Forested Environments  
**Venue:** IEEE NCA 2025  
**DOI:** https://doi.org/10.1109/NCA67271.2025.00034  
**Publisher:** IEEE Xplore  
**URL:** https://ieeexplore.ieee.org/document/11261587/

Why relevant:
- LoRaWAN architecture for rural/forested environments
- scalability and network reliability with many constrained field nodes

## Design takeaway

These works collectively support a staged architecture:

```
cheap scalar nodes -> long-range network -> smart / vision verification -> UAV / mobile confirmation
```

They do not imply that every deployment needs every layer.
