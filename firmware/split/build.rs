use std::{env, fs, io::Read, path::PathBuf};
use xz2::read::XzEncoder;

fn main() {
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    println!("cargo:rerun-if-changed=vial.json");
    let json = fs::read_to_string("vial.json").unwrap();
    let json = json::stringify(json::parse(&json).expect("invalid Vial definition"));
    let mut definition = Vec::new();
    XzEncoder::new(json.as_bytes(), 6)
        .read_to_end(&mut definition)
        .unwrap();
    fs::write(out.join("vial.xz"), definition).unwrap();

    println!("cargo:rerun-if-changed=memory.x");
    fs::copy("memory.x", out.join("memory.x")).unwrap();
    println!("cargo:rustc-link-search={}", out.display());
    for opt in ["--nmagic", "-Tlink.x", "-Tdefmt.x"] {
        println!("cargo:rustc-link-arg={opt}");
    }
}
