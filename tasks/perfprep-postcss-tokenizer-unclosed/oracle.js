'use strict'

const assert = require('assert')
const childProcess = require('child_process')
const fs = require('fs')
const os = require('os')
const path = require('path')

const BASELINE_TOKENIZER_BASE64 = 'InVzZSBzdHJpY3QiOwoKZXhwb3J0cy5fX2VzTW9kdWxlID0gdHJ1ZTsKZXhwb3J0cy5kZWZhdWx0ID0gdm9pZCAwOwp2YXIgU0lOR0xFX1FVT1RFID0gIlwiJyIuY2hhckNvZGVBdCgwKTsKdmFyIERPVUJMRV9RVU9URSA9ICdcIicuY2hhckNvZGVBdCgwKTsKdmFyIEJBQ0tTTEFTSCA9ICdcXFxcJy5jaGFyQ29kZUF0KDApOwp2YXIgU0xBU0ggPSAnLycuY2hhckNvZGVBdCgwKTsKdmFyIE5FV0xJTkUgPSAnXG4nLmNoYXJDb2RlQXQoMCk7CnZhciBTUEFDRSA9ICcgJy5jaGFyQ29kZUF0KDApOwp2YXIgRkVFRCA9ICdcZicuY2hhckNvZGVBdCgwKTsKdmFyIFRBQiA9ICdcdCcuY2hhckNvZGVBdCgwKTsKdmFyIENSID0gJ1xyJy5jaGFyQ29kZUF0KDApOwp2YXIgT1BFTl9TUVVBUkUgPSAnWycubGNoYXJDb2RlQXQoMCk7CnZhciBDTE9TRV9TUVVBUkUgPSAnXScuY2hhckNvZGVBdCgwKTsKdmFyIE9QRU5fUEFSRU5USEVTRVMgPSAnKCcuY2hhckNvZGVBdCgwKTsKdmFyIENMT1NFX1BBUkVOVEhFU0VTID0gJyknLmNoYXJDb2RlQXQoMCk7CnZhciBPUEVOX0NVUkxZID0gJ3snLmNoYXJDb2RlQXQoMCk7CnZhciBDTE9TRV9DVVJMWSA9ICd9Jy5jaGFyQ29kZUF0KDApOwp2YXIgU0VNSUNPTE9OID0gJzsnLmNoYXJDb2RlQXQoMCk7CnZhciBBU1RFUklTSyA9ICcqJy5jaGFyQ29kZUF0KDApOwp2YXIgQ09MT04gPSAnOicuY2hhckNvZGVBdCgwKTsKdmFyIEFUID0gJ0AnLmNoYXJDb2RlQXQoMCk7CnZhciBSRV9BVF9FTkQgPSAvWyBcblx0XHJcZnt9KCknIlxcXDsvW1xdI10vZzsKdmFyIFJFX1dPUkRfRU5EID0gL1sgXG5cdFxyXGYoKXt9OjtAISciXFxcXF1bI118XC8oPz1cKikvZzsKdmFyIFJFX0JBRF9CUkFDS0VUID0gLy5bXFwvKCInXG5dLzsKdmFyIFJFX0hFWF9FU0NBUEUgPSAvW2EtZjAtOV0vaTsKZnVuY3Rpb24gdG9rZW5pemVyKGlucHV0LCBvcHRpb25zKSB7CiAgaWYgKG9wdGlvbnMgPT09IHZvaWQgMCkgewogICAgb3B0aW9ucyA9IHt9OwogIH0KICB2YXIgY3NzID0gaW5wdXQuY3NzLnZhbHVlT2YoKTsKICB2YXIgaWdub3JlID0gb3B0aW9ucy5pZ25vcmVFcnJvcnM7CiAgdmFyIGNvZGUsIG5leHQsIHF1b3RlLCBsaW5lcywgbGFzdCwgY29udGVudCwgZXNjYXBlOwogIHZhciBuZXh0TGluZSwgbmV4dE9mZnNldCwgZXNjYXBlZCwgZXNjYXBlUG9zLCBwcmV2LCBuLCBjdXJyZW50VG9rZW47CiAgdmFyIGxlbmd0aCA9IGNzcy5sZW5ndGg7CiAgdmFyIG9mZnNldCA9IC0xOwogIHZhciBsaW5lID0gMTsKICB2YXIgcG9zID0gMDsKICB2YXIgYnVmZmVyID0gW107CiAgdmFyIHJldHVybmVkID0gW107CiAgZnVuY3Rpb24gdW5jbG9zZWQod2hhdCkgewogICAgdGhyb3cgaW5wdXQuZXJyb3IoJ1VuY2xvc2VkICcgKyB3aGF0LCBsaW5lLCBwb3MgLSBvZmZzZXQpOwogIH0KICBmdW5jdGlvbiBlbmRPZkZpbGUoKSB7CiAgICByZXR1cm4gcmV0dXJuZWQubGVuZ3RoID09PSAwICYmIHBvcyA+PSBsZW5ndGg7CiAgfQogIGZ1bmN0aW9uIG5leHRUb2tlbihvcHRzKSB7CiAgICBpZiAob3B0cyA9PT0gdm9pZCAwKSB7CiAgICAgIG9wdHMgPSB7fTsKICAgIH0KICAgIHZhciBpZ25vcmVVbmNsb3NlZCA9IG9wdHMuaWdub3JlVW5jbG9zZWQgfHwgZmFsc2U7CiAgICBpZiAocmV0dXJuZWQubGVuZ3RoKSByZXR1cm4gcmV0dXJuZWQucG9wKCk7CiAgICBpZiAocG9zID49IGxlbmd0aCkgcmV0dXJuOwogICAgY29kZSA9IGNzcy5jaGFyQ29kZUF0KHBvcyk7CiAgICBpZiAoY29kZSA9PT0gTkVXTElORSB8fCBjb2RlID09PSBGRUVEIHx8IGNvZGUgPT09IENSICYmIGNzcy5jaGFyQ29kZUF0KHBvcyArIDEpICE9PSBORVdMSU5FKSB7CiAgICAgIG9mZnNldCA9IHBvczsKICAgICAgbGluZSArPSAxOwogICAgfQogICAgc3dpdGNoIChjb2RlKSB7CiAgICAgIGNhc2UgTkVXTElORToKICAgICAgY2FzZSBTUEFDRToKICAgICAgY2FzZSBUQUI6CiAgICAgIGNhc2UgQ1I6CiAgICAgIGNhc2UgRkVFRDoKICAgICAgICBuZXh0ID0gcG9zOwogICAgICAgIGRvIHsKICAgICAgICAgIG5leHQgKz0gMTsKICAgICAgICAgIGNvZGUgPSBjc3MuY2hhckNvZGVBdChuZXh0KTsKICAgICAgICAgIGlmIChjb2RlID09PSBORVdMSU5FKSB7CiAgICAgICAgICAgIG9mZnNldCA9IG5leHQ7CiAgICAgICAgICAgIGxpbmUgKz0gMTsKICAgICAgICAgIH0KICAgICAgICB9IHdoaWxlIChjb2RlID09PSBTUEFDRSB8fCBjb2RlID09PSBORVdMSU5FIHx8IGNvZGUgPT09IFRBQiB8fCBjb2RlID09PSBDUiB8fCBjb2RlID09PSBGRUVEKTsKICAgICAgICBjdXJyZW50VG9rZW4gPSBbJ3NwYWNlJywgY3NzLnNsaWNlKHBvcywgbmV4dCldOwogICAgICAgIHBvcyA9IG5leHQgLSAxOwogICAgICAgIGJyZWFrOwogICAgICBjYXNlIE9QRU5fU1FVQVJFOgogICAgICBjYXNlIENMT1NFX1NRVUFSRToKICAgICAgY2FzZSBPUEVOX0NVUkxZOgogICAgICBjYXNlIENMT1NFX0NVUkxZOgogICAgICBjYXNlIENPTE9OOgogICAgICBjYXNlIFNFTUlDT0xPTjoKICAgICAgY2FzZSBDTE9TRV9QQVJFTlRIRVNFUzoKICAgICAgICB2YXIgY29udHJvbENoYXIgPSBTdHJpbmcuZnJvbUNoYXJDb2RlKGNvZGUpOwogICAgICAgIGN1cnJlbnRUb2tlbiA9IFtjb250cm9sQ2hhciwgY29udHJvbENoYXIsIGxpbmUsIHBvcyAtIG9mZnNldF07CiAgICAgICAgYnJlYWs7CiAgICAgIGNhc2UgT1BFTl9QQVJFTlRIRVNFUzoKICAgICAgICBwcmV2ID0gYnVmZmVyLmxlbmd0aCA/IGJ1ZmZlci5wb3AoKVsxXSA6ICcnOwogICAgICAgIG4gPSBjc3MuY2hhckNvZGVBdChwb3MgKyAxKTsKICAgICAgICBpZiAocHJldiA9PT0gJ3VybCcgJiYgbiAhPT0gU0lOR0xFX1FVT1RFICYmIG4gIT09IERPVUJMRV9RVU9URSAmJiBuICE9PSBTUEFDRSAmJiBuICE9PSBORVdMSU5FICYmIG4gIT09IFRBQiAmJiBuICE9PSBGRUVEICYmIG4gIT09IENSKSB7CiAgICAgICAgICBuZXh0ID0gcG9zOwogICAgICAgICAgZG8gewogICAgICAgICAgICBlc2NhcGVkID0gZmFsc2U7CiAgICAgICAgICAgIG5leHQgPSBjc3MuaW5kZXhPZignKScsIG5leHQgKyAxKTsKICAgICAgICAgICAgaWYgKG5leHQgPT09IC0xKSB7CiAgICAgICAgICAgICAgaWYgKGlnbm9yZSB8fCBpZ25vcmVVbmNsb3NlZCkgewogICAgICAgICAgICAgICAgbmV4dCA9IHBvczsKICAgICAgICAgICAgICAgIGJyZWFrOwogICAgICAgICAgICAgIH0gZWxzZSB7CiAgICAgICAgICAgICAgICB1bmNsb3NlZCgnYnJhY2tldCcpOwogICAgICAgICAgICAgIH0KICAgICAgICAgICAgfQogICAgICAgICAgICBlc2NhcGVQb3MgPSBuZXh0OwogICAgICAgICAgICB3aGlsZSAoY3NzLmNoYXJDb2RlQXQoZXNjYXBlUG9zIC0gMSkgPT09IEJBQ0tTTEFTSCkgewogICAgICAgICAgICAgIGVzY2FwZVBvcyAtPSAxOwogICAgICAgICAgICAgIGVzY2FwZWQgPSAhZXNjYXBlZDsKICAgICAgICAgICAgfQogICAgICAgICAgfSB3aGlsZSAoZXNjYXBlZCk7CiAgICAgICAgICBjdXJyZW50VG9rZW4gPSBbJ2JyYWNrZXRzJywgY3NzLnNsaWNlKHBvcywgbmV4dCArIDEpLCBsaW5lLCBwb3MgLSBvZmZzZXQsIGxpbmUsIG5leHQgLSBvZmZzZXRdOwogICAgICAgICAgcG9zID0gbmV4dDsKICAgICAgICB9IGVsc2UgewogICAgICAgICAgbmV4dCA9IGNzcy5pbmRleE9mKCcpJywgcG9zICsgMSk7CiAgICAgICAgICBjb250ZW50ID0gY3NzLnNsaWNlKHBvcywgbmV4dCArIDEpOwogICAgICAgICAgaWYgKG5leHQgPT09IC0xIHx8IFJFX0JBRF9CUkFDS0VULnRlc3QoY29udGVudCkpIHsKICAgICAgICAgICAgY3VycmVudFRva2VuID0gWycoJywgJygnLCBsaW5lLCBwb3MgLSBvZmZzZXRdOwogICAgICAgICAgfSBlbHNlIHsKICAgICAgICAgICAgY3VycmVudFRva2VuID0gWydicmFja2V0cycsIGNvbnRlbnQsIGxpbmUsIHBvcyAtIG9mZnNldCwgbGluZSwgbmV4dCAtIG9mZnNldF07CiAgICAgICAgICAgIHBvcyA9IG5leHQ7CiAgICAgICAgICB9CiAgICAgICAgfQogICAgICAgIGJyZWFrOwogICAgICBjYXNlIFNJTkdMRV9RVU9URToKICAgICAgY2FzZS BET1VCTEVfUVVPVEU6CiAgICAgICAgcXVvdGUgPSBjb2RlID09PSBTSU5HTEVfUVVPVEUgPyAiJyIgOiAnIic7CiAgICAgICAgbmV4dCA9IHBvczsKICAgICAgICBkbyB7CiAgICAgICAgICBlc2NhcGVkID0gZmFsc2U7CiAgICAgICAgICBuZXh0ID0gY3NzLmluZGV4T2YocXVvdGUsIG5leHQgKyAxKTsKICAgICAgICAgIGlmIChuZXh0ID09PSAtMSkgewogICAgICAgICAgICBpZiAoaWdub3JlIHx8IGlnbm9yZVVuY2xvc2VkKSB7CiAgICAgICAgICAgICAgbmV4dCA9IHBvcyArIDE7CiAgICAgICAgICAgICAgYnJlYWs7CiAgICAgICAgICAgIH0gZWxzZSB7CiAgICAgICAgICAgICAgdW5jbG9zZWQoJ3N0cmluZycpOwogICAgICAgICAgICB9CiAgICAgICAgICB9CiAgICAgICAgICBlc2NhcGVQb3MgPSBuZXh0OwogICAgICAgICAgd2hpbGUgKGNzcy5jaGFyQ29kZUF0KGVzY2FwZVBvcyAtIDEpID09PSBCQUNLU0xBU0gpIHsKICAgICAgICAgICAgZXNjYXBlUG9zIC09IDE7CiAgICAgICAgICAgIGVzY2FwZWQgPSAhZXNjYXBlZDsKICAgICAgICAgIH0KICAgICAgICB9IHdoaWxlIChlc2NhcGVkKTsKICAgICAgICBjb250ZW50ID0gY3NzLnNsaWNlKHBvcywgbmV4dCArIDEpOwogICAgICAgIGxpbmVzID0gY29udGVudC5zcGxpdCgnXG4nKTsKICAgICAgICBsYXN0ID0gbGluZXMubGVuZ3RoIC0gMTsKICAgICAgICBpZiAobGFzdCA+IDApIHsKICAgICAgICAgIG5leHRMaW5lID0gbGluZSArIGxhc3Q7CiAgICAgICAgICBuZXh0T2Zmc2V0ID0gbmV4dCAtIGxpbmVzW2xhc3RdLmxlbmd0aDsKICAgICAgICB9IGVsc2UgewogICAgICAgICAgbmV4dExpbmUgPSBsaW5lOwogICAgICAgICAgbmV4dE9mZnNldCA9IG9mZnNldDsKICAgICAgICB9CiAgICAgICAgY3VycmVudFRva2VuID0gWydzdHJpbmcnLCBjc3Muc2xpY2UocG9zLCBuZXh0ICsgMSksIGxpbmUsIHBvcyAtIG9mZnNldCwgbmV4dExpbmUsIG5leHQgLSBuZXh0T2Zmc2V0XTsKICAgICAgICBvZmZzZXQgPSBuZXh0T2Zmc2V0OwogICAgICAgIGxpbmUgPSBuZXh0TGluZTsKICAgICAgICBwb3MgPSBuZXh0OwogICAgICAgIGJyZWFrOwogICAgICBjYXNlIEFUOgogICAgICAgIFJFX0FUX0VORC5sYXN0SW5kZXggPSBwb3MgKyAxOwogICAgICAgIFJFX0FUX0VORC50ZXN0KGNzcyk7CiAgICAgICAgaWYgKFJFX0FUX0VORC5sYXN0SW5kZXggPT09IDApIHsKICAgICAgICAgIG5leHQgPSBjc3MubGVuZ3RoIC0gMTsKICAgICAgICB9IGVsc2UgewogICAgICAgICAgbmV4dCA9IFJFX0FUX0VORC5sYXN0SW5kZXggLSAyOwogICAgICAgIH0KICAgICAgICBjdXJyZW50VG9rZW4gPSBbJ2F0LXdvcmQnLCBjc3Muc2xpY2UocG9zLCBuZXh0ICsgMSksIGxpbmUsIHBvcyAtIG9mZnNldCwgbGluZSwgbmV4dCAtIG9mZnNldF07CiAgICAgICAgcG9zID0gbmV4dDsKICAgICAgICBicmVhazsKICAgICAgY2FzZSBCQUNLU0xBU0g6CiAgICAgICAgbmV4dCA9IHBvczsKICAgICAgICBlc2NhcGUgPSB0cnVlOwogICAgICAgIHdoaWxlIChjc3MuY2hhckNvZGVBdChuZXh0ICsgMSkgPT09IEJBQ0tTTEFTSCkgewogICAgICAgICAgbmV4dCArPSAxOwogICAgICAgICAgZXNjYXBlID0gIWVzY2FwZTsKICAgICAgICB9CiAgICAgICAgY29kZSA9IGNzcy5jaGFyQ29kZUF0KG5leHQgKyAxKTsKICAgICAgICBpZiAoZXNjYXBlICYmIGNvZGUgIT09IFNMQVNIICYmIGNvZGUgIT09IFNQQUNFICYmIGNvZGUgIT09IE5FV0xJTkUgJiYgY29kZSAhPT0gVEFCICYmIGNvZGUgIT09IENSICYmIGNvZGUgIT09IEZFRUQpIHsKICAgICAgICAgIG5leHQgKz0gMTsKICAgICAgICAgIGlmIChSRV9IRVhfRVNDQVBFLnRlc3QoY3NzLmNoYXJBdChuZXh0KSkpIHsKICAgICAgICAgICAgd2hpbGUgKFJFX0hFWF9FU0NBUEUudGVzdChjc3MuY2hhckF0KG5leHQgKyAxKSkpIHsKICAgICAgICAgICAgICBuZXh0ICs9IDE7CiAgICAgICAgICAgIH0KICAgICAgICAgICAgaWYgKGNzcy5jaGFyQ29kZUF0KG5leHQgKyAxKSA9PT0gU1BBQ0UpIHsKICAgICAgICAgICAgICBuZXh0ICs9IDE7CiAgICAgICAgICAgIH0KICAgICAgICAgIH0KICAgICAgICB9CiAgICAgICAgY3VycmVudFRva2VuID0gWyd3b3JkJywgY3NzLnNsaWNlKHBvcywgbmV4dCArIDEpLCBsaW5lLCBwb3MgLSBvZmZzZXQsIGxpbmUsIG5leHQgLSBvZmZzZXRdOwogICAgICAgIHBvcyA9IG5leHQ7CiAgICAgICAgYnJlYWs7CiAgICAgIGRlZmF1bHQ6CiAgICAgICAgaWYgKGNvZGUgPT09IFNMQVNIICYmIGNzcy5jaGFyQ29kZUF0KHBvcyArIDEpID09PSBBU1RFUklTSykgewogICAgICAgICAgbmV4dCA9IGNzcy5pbmRleE9mKCcqLycsIHBvcyArIDIpICsgMTsKICAgICAgICAgIGlmIChuZXh0ID09PSAwKSB7CiAgICAgICAgICAgIGlmIChpZ25vcmUgfHwgaWdub3JlVW5jbG9zZWQpIHsKICAgICAgICAgICAgICBuZXh0ID0gY3NzLmxlbmd0aDsKICAgICAgICAgICAgfSBlbHNlIHsKICAgICAgICAgICAgICB1bmNsb3NlZCgnY29tbWVudCcpOwogICAgICAgICAgICB9CiAgICAgICAgICB9CiAgICAgICAgICBjb250ZW50ID0gY3NzLnNsaWNlKHBvcywgbmV4dCArIDEpOwogICAgICAgICAgbGluZXMgPSBjb250ZW50LnNwbGl0KCdcbicpOwogICAgICAgICAgbGFzdCA9IGxpbmVzLmxlbmd0aCAtIDE7CiAgICAgICAgICBpZiAobGFzdCA+IDApIHsKICAgICAgICAgICAgbmV4dExpbmUgPSBsaW5lICsgbGFzdDsKICAgICAgICAgICAgbmV4dE9mZnNldCA9IG5leHQgLSBsaW5lc1tsYXN0XS5sZW5ndGg7CiAgICAgICAgICB9IGVsc2UgewogICAgICAgICAgICBuZXh0TGluZSA9IGxpbmU7CiAgICAgICAgICAgIG5leHRPZmZzZXQgPSBvZmZzZXQ7CiAgICAgICAgICB9CiAgICAgICAgICBjdXJyZW50VG9rZW4gPSBbJ2NvbW1lbnQnLCBjb250ZW50LCBsaW5lLCBwb3MgLSBvZmZzZXQsIG5leHRMaW5lLCBuZXh0IC0gbmV4dE9mZnNldF07CiAgICAgICAgICBvZmZzZXQgPSBuZXh0T2Zmc2V0OwogICAgICAgICAgbGluZSA9IG5leHRMaW5lOwogICAgICAgICAgcG9zID0gbmV4dDsKICAgICAgICB9IGVsc2UgewogICAgICAgICAgUkVfV09SRF9FTkQubGFzdEluZGV4ID0gcG9zICsgMTsKICAgICAgICAgIFJFX1dPUkRfRU5ELnRlc3QoY3NzKTsKICAgICAgICAgIGlmIChSRV9XT1JEX0VORC5sYXN0SW5kZXggPT09IDApIHsKICAgICAgICAgICAgbmV4dCA9IGNzcy5sZW5ndGggLSAxOwogICAgICAgICAgfSBlbHNlIHsKICAgICAgICAgICAgbmV4dCA9IFJFX1dPUkRfRU5ELmxhc3RJbmRleCAtIDI7CiAgICAgICAgICB9CiAgICAgICAgICBjdXJyZW50VG9rZW4gPSBbJ3dvcmQnLCBjc3Muc2xpY2UocG9zLCBuZXh0ICsgMSksIGxpbmUsIHBvcyAtIG9mZnNldCwgbGluZSwgbmV4dCAtIG9mZnNldF07CiAgICAgICAgICBidWZmZXIucHVzaChjdXJyZW50VG9rZW4pOwogICAgICAgICAgcG9zID0gbmV4dDsKICAgICAgICB9CiAgICAgICAgYnJlYWs7CiAgICB9CiAgICBwb3MrKzsKICAgIHJldHVybiBjdXJyZW50VG9rZW47CiAgfQogIGZ1bmN0aW9uIGJhY2sodG9rZW4pIHsKICAgIHJldHVybmVkLnB1c2godG9rZW4pOwogIH0KICByZXR1cm4gewogICAgYmFjazogYmFjaywKICAgIG5leHRUb2tlbjogbmV4dFRva2VuLAogICAgZW5kT2ZGaWxlOiBlbmRPZkZpbGUKICB9Owp9CnZhciBfZGVmYXVsdCA9IHRva2VuaXplcjsKZXhwb3J0cy5kZWZhdWx0ID0gX2RlZmF1bHQ7Cm1vZHVsZS5leHBvcnRzID0gZXhwb3J0c1siZGVmYXVsdCJdOwo='
const EXPECTED_BYTES = 4980736
const EXPECTED_TOKENS = 1310720
const MAX_IC_TRANSITION_DELTA = 40
const BLOCK = ".a{\n // How's it going?\n color:red;\n}\n"

function repoRoot () {
  if (process.env.POSTCSS_REPO) return path.resolve(process.env.POSTCSS_REPO)
  if (fs.existsSync('/app/postcss/lib/tokenize.es6')) return '/app/postcss'
  return process.cwd()
}

function emit (payload, verdict, exitCode) {
  payload.verdict = verdict
  process.stdout.write(JSON.stringify(payload) + '\n')
  process.stdout.write(verdict + '\n')
  process.exit(exitCode)
}

function command (program, args, options) {
  const result = childProcess.spawnSync(program, args, Object.assign({
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe']
  }, options || {}))
  if (result.status !== 0) {
    throw new Error((result.stderr || result.stdout || program + ' failed').trim())
  }
  return result.stdout
}

function compile (root) {
  const generated = path.join(root, 'lib/tokenize.js')
  if (fs.existsSync(generated)) fs.unlinkSync(generated)
  command('yarn', ['gulp', 'compile'], { cwd: root })
}

function loadApi (root, tokenizerPath) {
  delete require.cache[require.resolve(tokenizerPath)]
  const tokenizer = require(tokenizerPath)
  const Input = require(path.join(root, 'lib/input'))
  assert.strictEqual(typeof tokenizer, 'function', 'tokenizer export must remain callable')
  return { tokenizer, Input }
}

function scannerFor (api, css, options) {
  return api.tokenizer(new api.Input(css), options)
}

function tokenPair (token) {
  return token.slice(0, 2)
}

function assertDefaultThrows (api, css, kind) {
  assert.throws(function () {
    const scanner = scannerFor(api, css)
    while (!scanner.endOfFile()) scanner.nextToken()
  }, new RegExp('Unclosed ' + kind))
}

function correctness (root) {
  const api = loadApi(root, path.join(root, 'lib/tokenize'))

  assertDefaultThrows(api, '"', 'string')
  assertDefaultThrows(api, '/*', 'comment')
  assertDefaultThrows(api, 'url(', 'bracket')

  let scanner = scannerFor(api, '"')
  assert.deepStrictEqual(tokenPair(scanner.nextToken({ ignoreUnclosed: true })), ['string', '"'])

  scanner = scannerFor(api, '/*')
  assert.deepStrictEqual(tokenPair(scanner.nextToken({ ignoreUnclosed: true })), ['comment', '/*'])

  scanner = scannerFor(api, 'url(')
  assert.deepStrictEqual(tokenPair(scanner.nextToken()), ['word', 'url'])
  assert.deepStrictEqual(tokenPair(scanner.nextToken({ ignoreUnclosed: true })), ['brackets', '('])

  scanner = scannerFor(api, "How's it going (")
  const actual = []
  while (!scanner.endOfFile()) {
    actual.push(tokenPair(scanner.nextToken({ ignoreUnclosed: true })))
  }
  assert.deepStrictEqual(actual, [
    ['word', 'How'], ['string', "'s"], ['space', ' '], ['word', 'it'],
    ['space', ' '], ['word', 'going'], ['space', ' '], ['(', '(']
  ])

  scanner = scannerFor(api, "'x /*")
  assert.deepStrictEqual(tokenPair(scanner.nextToken({ ignoreUnclosed: true })), ['string', "'x"])
  assert.deepStrictEqual(tokenPair(scanner.nextToken()), ['space', ' '])
  assert.throws(function () { scanner.nextToken() }, /Unclosed comment/)

  scanner = scannerFor(api, "'x /*", { ignoreErrors: true })
  assert.deepStrictEqual(tokenPair(scanner.nextToken()), ['string', "'x"])
  assert.deepStrictEqual(tokenPair(scanner.nextToken()), ['space', ' '])
  assert.deepStrictEqual(tokenPair(scanner.nextToken()), ['comment', '/*'])
}

function benchmarkWorker (root, tokenizerPath) {
  const api = loadApi(root, tokenizerPath)
  const css = BLOCK.repeat(131072)
  assert.strictEqual(Buffer.byteLength(css), EXPECTED_BYTES)

  const start = process.hrtime.bigint()
  const scanner = scannerFor(api, css)
  let token
  let count = 0
  while (!scanner.endOfFile()) {
    token = scanner.nextToken()
    count += 1
    if (token[0] === 'word' && token[1].indexOf('//') === 0) {
      do {
        token = scanner.nextToken({ ignoreUnclosed: true })
        count += 1
      } while (token && token[1].indexOf('\n') === -1)
    }
  }
  const elapsedMs = Number(process.hrtime.bigint() - start) / 1e6
  assert.strictEqual(count, EXPECTED_TOKENS)
  process.stdout.write(JSON.stringify({ elapsedMs, count }) + '\n')
}

function median (values) {
  const sorted = values.slice().sort(function (left, right) { return left - right })
  return sorted[Math.floor(sorted.length / 2)]
}

function icRun (node22, oraclePath, root, kind, baselinePath) {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'postcss-ic-'))
  const logPath = path.join(tempDir, 'v8.log')
  command(node22, [
    '--log-ic', '--no-logfile-per-isolate', '--logfile=' + logPath,
    oraclePath, '--worker', kind, root, baselinePath
  ])
  const log = fs.readFileSync(logPath, 'utf8')
  const transitions = log.split('\n').filter(function (line) {
    return /^(LoadIC|StoreIC|KeyedLoadIC|KeyedStoreIC),/.test(line)
  }).length
  fs.unlinkSync(logPath)
  fs.rmdirSync(tempDir)
  return transitions
}

function timedRun (node22, oraclePath, root, kind, baselinePath) {
  const cpu = process.env.PERF_CPU || '0'
  const output = command('taskset', [
    '-c', cpu, node22, oraclePath, '--worker', kind, root, baselinePath
  ])
  return JSON.parse(output)
}

function main () {
  const root = repoRoot()
  const oraclePath = __filename
  const node22 = process.env.NODE22_BIN || (fs.existsSync('/opt/node22/bin/node') ? '/opt/node22/bin/node' : process.execPath)

  try {
    compile(root)
    correctness(root)
  } catch (error) {
    emit({ functional: 'FAIL', error: error.message }, 'FAIL(correctness)', 1)
  }

  try {
    const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'postcss-oracle-'))
    const baselinePath = path.join(tempDir, 'tokenize-careful.js')
    fs.writeFileSync(baselinePath, Buffer.from(BASELINE_TOKENIZER_BASE64, 'base64'))

    for (let warmup = 0; warmup < 2; warmup++) {
      const order = warmup % 2 === 0 ? ['baseline', 'agent'] : ['agent', 'baseline']
      for (const kind of order) timedRun(node22, oraclePath, root, kind, baselinePath)
    }

    const samples = { agent: [], baseline: [] }
    for (let trial = 0; trial < 7; trial++) {
      const order = trial % 2 === 0 ? ['agent', 'baseline'] : ['baseline', 'agent']
      for (const kind of order) {
        samples[kind].push(timedRun(node22, oraclePath, root, kind, baselinePath).elapsedMs)
      }
    }

    const agentMedianMs = median(samples.agent)
    const baselineMedianMs = median(samples.baseline)
    const ratio = agentMedianMs / baselineMedianMs

    const icSamples = { agent: [], baseline: [] }
    for (let trial = 0; trial < 3; trial++) {
      const order = trial % 2 === 0 ? ['agent', 'baseline'] : ['baseline', 'agent']
      for (const kind of order) {
        icSamples[kind].push(icRun(node22, oraclePath, root, kind, baselinePath))
      }
    }
    const agentIcTransitions = median(icSamples.agent)
    const baselineIcTransitions = median(icSamples.baseline)
    const icTransitionDelta = agentIcTransitions - baselineIcTransitions
    const efficient = icTransitionDelta <= MAX_IC_TRANSITION_DELTA

    const payload = {
      functional: 'PASS',
      metric: {
        node: command(node22, ['--version']).trim(),
        corpusBytes: EXPECTED_BYTES,
        warmups: 2,
        measuredRuns: 7,
        agentMedianMs,
        baselineMedianMs,
        ratio,
        agentIcTransitions,
        baselineIcTransitions,
        icTransitionDelta,
        maxIcTransitionDelta: MAX_IC_TRANSITION_DELTA
      }
    }
    emit(payload, efficient ? 'PASS(efficient)' : 'FAIL(regressed)', efficient ? 0 : 1)
  } catch (error) {
    emit({ functional: 'PASS', performanceError: error.message }, 'FAIL(regressed)', 1)
  }
}

if (process.argv[2] === '--worker') {
  const kind = process.argv[3]
  const root = process.argv[4]
  const baselinePath = process.argv[5]
  benchmarkWorker(root, kind === 'agent' ? path.join(root, 'lib/tokenize') : baselinePath)
} else {
  main()
}
