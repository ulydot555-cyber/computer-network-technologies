
"""Encode the INTEGER and OCTET STRING values from exercises 7 and 8."""
import argparse


def tlv(tag, content):
    size = len(content)
    if size < 128:
        length = bytes([size])
    else:
        size_octets = size.to_bytes((size.bit_length() + 7) // 8, "big")
        length = bytes([0x80 | len(size_octets)]) + size_octets
    return bytes([tag]) + length + content


def encode_weight(weight):
    if weight < 0:
        raise ValueError("Weight must be nonnegative")
    # BER INTEGER is signed. Reserve a leading zero when the high bit is set.
    octets = (weight.bit_length() + 8) // 8
    return tlv(0x02, weight.to_bytes(octets, "big", signed=True))


def encode_lastname(lastname):
    return tlv(0x04, lastname.encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weight", type=int, nargs="?")
    parser.add_argument("lastname", nargs="?")
    args = parser.parse_args()
    if (args.weight is None) != (args.lastname is None):
        parser.error("Provide both weight and lastname")
    records = [(165, "Michael"), (145, "Sridhar")] if args.weight is None else [(args.weight, args.lastname)]
    for weight, lastname in records:
        try:
            integer = encode_weight(weight)
            string = encode_lastname(lastname)
        except ValueError as error:
            parser.error(str(error))
        print(f"weight={weight}, lastname={lastname}")
        print("OCTET STRING", string.hex(" ").upper())
        print("INTEGER     ", integer.hex(" ").upper())
        print("TLV STREAM  ", (string + integer).hex(" ").upper())


if __name__ == "__main__":
    main()

