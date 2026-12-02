#!/bin/sh
# Retry writing device_mode to the sleepy Hue switch module. Success = z2m publishes the device state
# after the set (it does that only on a successful write) and logs no failure for it.
cd /home/claude; rm -f blinds-mode.done
end=$(( $(date +%s) + ${1:-3600} ))
while [ $(date +%s) -lt $end ]; do
  t=$(date "+%Y-%m-%d %H:%M:%S")
  sh zq.sh "Loft Bedroom/Blinds Switch/set" "{\"device_mode\":\"dual_push_button\"}"
  sleep 15
  L=$(journalctl -u zigbee2mqtt --since "$t")
  if ! echo "$L" | grep -q "device_mode. to .Loft Bedroom/Blinds Switch. failed" && \
       echo "$L" | grep -q "MQTT publish: topic .zigbee2mqtt/Loft Bedroom/Blinds Switch., payload"; then
    echo "OK write accepted (sent $t)" > blinds-mode.done; exit 0
  fi
done
echo TIMEOUT > blinds-mode.done
