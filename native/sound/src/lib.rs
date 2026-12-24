//! OptimaX sound: обробка мікрофона «для всіх програм одразу» всередині Equalizer APO і саундпад.
pub mod chain;
pub mod dsp;
pub mod media;
pub mod shm;
mod vst;
pub use vst::VSTPluginMain;
