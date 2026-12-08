
export class Pairing {
  constructor(setId, pieceId, position = 0) {
    this.setId = setId;
    this.pieceId = pieceId;
    this.position = position;
  }

  get key() {
    return `${this.setId}/${this.pieceId}`;
  }
}
