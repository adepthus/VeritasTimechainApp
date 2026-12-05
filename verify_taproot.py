from embit import bip39, bip32, ec
from embit.hashes import tagged_hash

# Test mnemonic
mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
seed = bip39.mnemonic_to_seed(mnemonic)
root = bip32.HDKey.from_seed(seed)
child = root.derive("m/86h/0h/0h/0/0")
privkey = child.key
pubkey = privkey.get_public_key()

print("Mnemonic valid:", bip39.mnemonic_is_valid(mnemonic))
print("Internal Pubkey:", pubkey.xonly().hex())

# BIP-86/BIP-341 Tweaking
tweaked_pubkey = pubkey.taproot_tweak(b"")
tweaked_privkey = privkey.taproot_tweak(b"")

print("Tweaked Pubkey:", tweaked_pubkey.xonly().hex())

# Create a test sighash
message = b"Veritas Test Message"
sighash = tagged_hash("TapSighash", message)

# Sign with tweaked private key (schnorr_sign generates standard 64-byte BIP-340 sig)
sig = tweaked_privkey.schnorr_sign(sighash)
print("Signature:", sig.serialize().hex())
print("Signature length:", len(sig.serialize()))

# Verify signature against tweaked public key
verified = tweaked_pubkey.schnorr_verify(sig, sighash)
print("Signature verified:", verified)
