set -x
sw_vers
for k in xml bin; do python3 tools/shortcut/make.py "/tmp/$k.shortcut" $([ $k = bin ] && echo b); perl -e 'alarm 60;exec @ARGV' shortcuts sign --mode anyone --input /tmp/$k.shortcut --output "/tmp/signed-$k.shortcut"; echo "sign $k exit $?"; ls -la /tmp/signed-$k.shortcut && { echo "BEGIN-$k"; base64 -i /tmp/signed-$k.shortcut; echo "END-$k"; }; done
clang -fobjc-arc -framework Foundation tools/shortcut/probe.m -o /tmp/probe && /tmp/probe
C=$(ls -d /System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld/dyld_shared_cache_arm64e | head -1); ls -la $(dirname $C)
for f in $(dirname $C)/*; do strings -n 8 $f | grep -E 'WFHKSample|HealthSample.*Group|SampleFiltering|WFContentItem(Sort|Limit|Filter|Group)|filter\.health' ; done | sort -u | head -200
find /System/Library/PrivateFrameworks/{WorkflowKit,ActionKit,ContentKit}.framework -name '*.plist' -o -name '*.json' | head -40
grep -rlE 'WFHKSample|filter\.health' /System/Library/PrivateFrameworks/{WorkflowKit,ActionKit,ContentKit}.framework 2>/dev/null | head
xcrun simctl list runtimes; xcrun simctl list devices available | head -40
for R in /Library/Developer/CoreSimulator/Volumes/*/Library/Developer/CoreSimulator/Profiles/Runtimes/*.simruntime; do echo "$R"; ls "$R/Contents/Resources/RuntimeRoot/Applications"; grep -rlE 'WFHKSample' "$R/Contents/Resources/RuntimeRoot/System/Library/PrivateFrameworks/"{WorkflowKit,ActionKit,ContentKit,WorkflowUI}.framework | head; for f in $(grep -rlE 'WFHKSample' "$R/Contents/Resources/RuntimeRoot/System/Library/PrivateFrameworks/"{WorkflowKit,ActionKit,ContentKit}.framework); do strings "$f" | grep -E 'WFHK|SampleFiltering' | sort -u | head -60; done; done
