#!/usr/bin/env python3
"""Exercise the 26C62 metadata child with a minimal IOService model."""
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = (root / 'package/ShengBattery.cpp').read_text()
begin = src.index('namespace ShengPack {')
end = src.index('#endif', begin)
model = r"""
#include <cassert>
#include <cstring>
struct OSSymbol {};
struct OSDictionary {};
static int fail, live, registrations;
struct IOService {
    const OSSymbol *serial = nullptr;
    OSDictionary *data = nullptr;
    IOService *provider = nullptr;
    bool hasID = false;
    IOService() { ++live; }
    virtual ~IOService() { --live; }
    void release() { delete this; }
    bool init() { return fail != 1; }
    bool setProperty(const char *k, unsigned long long id, unsigned bits) {
        assert(!strcmp(k,"ID") && !id && bits == 32);
        return hasID = fail != 2;
    }
    bool setProperty(const char *k, const OSSymbol *v) {
        assert(!strcmp(k,"Serial"));
        if (fail == 3) return false;
        serial = v;
        return true;
    }
    bool setProperty(const char *k, OSDictionary *v) {
        assert(!strcmp(k,"BatteryData"));
        if (fail == 4) return false;
        data = v;
        return true;
    }
    bool attach(IOService *p) { provider = p; return fail != 5; }
    void registerService() {
        assert(serial && data && provider && hasID);
        ++registrations;
    }
};
#define OSDeclareDefaultStructors(T)
#define OSDefineMetaClassAndStructors(T, B)
#define OSTypeAlloc(T) (fail == 6 ? nullptr : new T)
"""
test = r"""
int main() {
    IOService parent;
    ShengPack::AppleSmartBatteryPack *pack = nullptr;
    OSSymbol serial;
    OSDictionary first, second;
    ShengPack::publish(&parent, pack, nullptr, &first);
    ShengPack::publish(&parent, pack, &serial, nullptr);
    assert(!pack && !registrations);
    for (fail = 1; fail <= 6; ++fail) {
        ShengPack::publish(&parent, pack, &serial, &first);
        assert(!pack && !registrations && live == 1);
    }
    fail = 0;
    ShengPack::publish(&parent, pack, &serial, &first);
    assert(pack && pack->serial == &serial && pack->data == &first);
    assert(pack->provider == &parent && registrations == 1);
    fail = 4;
    ShengPack::publish(&parent, pack, &serial, &second);
    assert(pack->data == &first);
    fail = 0;
    for (int i = 0; i < 1000; ++i)
        ShengPack::publish(&parent, pack, &serial, &second);
    assert(pack->data == &second && registrations == 1 && live == 2);
    pack->release();
    assert(live == 1);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'pack'
    subprocess.run(['clang++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-x', 'c++', '-', '-o', exe],
                   input=model + src[begin:end] + test, text=True, check=True)
    subprocess.run([exe], check=True)
print('PASS: pack identity, failed setup, retry, refresh and single registration')
